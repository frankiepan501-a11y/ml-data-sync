"""Read-only daily reporting for the two local Mercado Libre stores."""
import asyncio
from collections import defaultdict
from contextlib import closing
from datetime import date as Date, datetime, time, timedelta
from decimal import Decimal
import json
import math
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
import httpx

from app import advertising, db, lingxing

STORES = {"MLM": (3383185411, "本土3店-墨西哥", "MXN"),
          "MLB": (2378517428, "巴西本土店", "BRL"),
          "CBT": (1502236229, "CBT-FULL 跨境店（墨西哥）", "USD")}
# CBT-FULL 在墨西哥站售卖，用 CBT 母账号令牌，订单走 /marketplace/orders（按包裹返回）。
API_SITE = {"CBT": "MLM"}
TOKEN_USER = {1502236229: 1502520822}
ZONES = {3383185411: "America/Mexico_City", 2378517428: "America/Sao_Paulo", 1502236229: "America/Mexico_City"}
TAIPEI = ZoneInfo("Asia/Taipei")
DAY = timedelta(days=1)


class Failure(Exception):
    def __init__(self, status, code, message, detail=None, headers=None):
        self.status = status
        self.error = dict(code=code, message=message, retryable=status >= 500 or status in (409, 425))
        if detail is not None:
            self.error["detail"] = detail
        self.headers = headers


def now():
    return datetime.now(TAIPEI)


def midnight(day, zone):
    return datetime.combine(day, time.min, zone).isoformat(timespec="milliseconds")


def local_closed_date(seller, order):
    raw = order.get("date_closed")
    if not raw:
        raise Failure(502, "order_missing_date_closed", "缓存订单缺少有效付款时间")
    try:
        closed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if closed.tzinfo is None:
            raise ValueError()
    except (TypeError, ValueError) as exc:
        raise Failure(502, "order_missing_date_closed", "缓存订单缺少有效付款时间") from exc
    return closed.astimezone(ZoneInfo(ZONES[seller])).date()


def read_cache(seller, start, end, timestamp):
    uri = Path(db.DB_PATH).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.execute("BEGIN")
        token = conn.execute("SELECT access_token, expires_at FROM tokens WHERE user_id=?",
                             (TOKEN_USER.get(seller, seller),)).fetchone()
        if not token or not token[0] or not token[1] or token[1] < timestamp + 300:
            raise Failure(503, "token_unavailable", "店铺令牌缺失或有效期不足五分钟")
        rows = conn.execute("""
            SELECT o.payload, json_extract(s.payload,'$.logistic_type'), o.fetched_at
            FROM ml_order_cache o LEFT JOIN ml_shipping_cache s
              ON s.shipment_id=json_extract(o.payload,'$.shipping.id') AND s.seller_id=o.seller_id
            WHERE o.seller_id=? AND (julianday(o.date_closed) IS NULL OR
              (julianday(o.date_closed)>=julianday(?, '-1 second') AND julianday(o.date_closed)<julianday(?, '+1 second')))
        """, (seller, start, end))
        return token, [(json.loads(payload), logistic, fetched) for payload, logistic, fetched in rows]


class Mercado:
    def __init__(self, client):
        self.client = client
        self.calls = 0

    async def get(self, path, params):
        if self.calls >= 20:
            raise Failure(503, "rate_limited", "本次请求已达到 20 次查询上限")
        self.calls += 1
        response = await self.client.get(path, params=params)
        if response.status_code == 429:
            delay = response.headers.get("Retry-After")
            raise Failure(503, "rate_limited", "平台限流，请稍后重试",
                          headers={"Retry-After": delay} if delay else None)
        if response.status_code != 200:
            raise Failure(502, "ml_upstream_error", f"平台查询返回 HTTP {response.status_code}")
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("invalid platform response")
        return data


def total(data):
    value = data["paging"]["total"]
    if type(value) is not int or value < 0:
        raise ValueError("invalid paging.total")
    return value


def totals():
    return dict(orders=0, units=0, gross_sales=Decimal(0))


def add(bucket, units, amount):
    bucket["orders"] += 1
    bucket["units"] += units
    bucket["gross_sales"] += amount


def aggregate(rows, seller, day, since, currency):
    history = defaultdict(lambda: dict(**totals(), cancelled_orders=0, cancelled_amount=Decimal(0)))
    fulfillment = {name: totals() for name in ("full", "other", "unknown")}
    items = {}
    partial = 0
    latest = None
    for order, logistic, fetched in rows:
        status = order["status"]
        if status not in ("paid", "partially_refunded", "cancelled"):
            continue
        if status == "cancelled" and not order.get("date_closed"):
            continue
        closed = local_closed_date(seller, order)
        if not since <= closed <= day:
            continue
        bucket = history[closed]
        units, amount = 0, Decimal(0)
        if not order["order_items"]:
            raise ValueError("empty order")
        for line in order["order_items"]:
            quantity = line["quantity"]
            price = Decimal(str(line["unit_price"]))
            if (type(quantity) is not int or quantity <= 0 or not price.is_finite() or price < 0
                    or line.get("currency_id", currency) != currency):
                raise ValueError("invalid order item")
            units += quantity
            amount += price * quantity
            if status != "cancelled" and closed == day:
                item = line["item"]
                entry = items.setdefault(item["id"], dict(item_id=item["id"], title=item.get("title"),
                    seller_sku=item.get("seller_sku") or item.get("seller_custom_field"), units=0, gross_sales=Decimal(0)))
                entry["units"] += quantity
                entry["gross_sales"] += price * quantity
        if closed == day:
            latest = max(latest or fetched, fetched)
        if status == "cancelled":
            bucket["cancelled_orders"] += 1
            bucket["cancelled_amount"] += amount
            continue
        add(bucket, units, amount)
        if closed == day:
            partial += status == "partially_refunded"
            group = "full" if logistic == "fulfillment" else "other" if logistic else "unknown"
            add(fulfillment[group], units, amount)
    current = dict(history[day], fulfillment=fulfillment, partially_refunded_orders=partial)
    ranked = sorted(items.values(), key=lambda x: (-x["gross_sales"], x["item_id"]))
    return current, history, ranked, latest


def in_search_window(raw, start, end):
    # 官方 date_closed 搜索会多带回截止时刻之后约一小时内的订单；只数真正落在 [start, end) 的。
    # 缺时间或无法解析时无法证明是溢出，仍计入，避免把真实缺缓存误判成完整。
    if not raw:
        return True
    try:
        closed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if closed.tzinfo is None:
            return True
    except (TypeError, ValueError):
        return True
    return datetime.fromisoformat(start) <= closed < datetime.fromisoformat(end)


async def live_total(ml, site, seller, start, end):
    marketplace = site in API_SITE
    path = "/marketplace/orders/search" if marketplace else "/orders/search"
    # CBT 参数不带 order. 前缀，paging.total 按包裹计，需翻页再数包裹内订单
    prefix = "" if marketplace else "order."
    params = {"seller": seller, f"{prefix}date_closed.from": start,
              f"{prefix}date_closed.to": end, "limit": 50, "offset": 0}
    fetched = counted = 0
    while True:
        page = await ml.get(path, params)
        count, rows = total(page), page.get("results")
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("invalid marketplace orders" if marketplace else "invalid orders")
        for row in rows:
            inner = (row.get("orders") or [row]) if marketplace else [row]
            if not isinstance(inner, list):
                raise ValueError("invalid pack")
            counted += sum(1 for order in inner if in_search_window(order.get("date_closed"), start, end))
        fetched += len(rows)
        if fetched == count:
            return counted
        if not rows or fetched > count:
            raise ValueError("incomplete marketplace orders" if marketplace else "incomplete orders")
        params["offset"] = fetched


async def claims(ml, seller, site, start, end):
    # players.* 不算平台要求的“过滤条件”，必须再带 site_id；日期用 range=date_created:after:…,before:…
    params = {"players.role": "respondent", "players.user_id": seller, "site_id": site,
              "range": f"date_created:after:{start},before:{end}", "offset": 0, "limit": 50}
    returns = 0
    while True:
        page = await ml.get("/post-purchase/v1/claims/search", params)
        count = total(page)
        rows = page.get("data", page.get("results"))
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("missing claims")
        returns += sum(row["type"] in ("returns", "return") for row in rows)
        params["offset"] += len(rows)
        if params["offset"] == count:
            return dict(opened_count=count, return_count=returns, source="post-purchase/v1/claims/search")
        if not rows or params["offset"] > count:
            raise ValueError("incomplete claims")


async def fx(day, currency):
    month = day.strftime("%Y-%m")
    for lookup in (month, (day.replace(day=1)-DAY).strftime("%Y-%m")):
        try:
            rate = (await lingxing.fetch_fx_rate(lookup, cached_token_only=True)).get(currency)
            if rate and math.isfinite(rate) and rate > 0:
                return dict(month=month, currency=currency, rate_to_cny=rate,
                            source="lingxing currencyMonth my_rate", fallback_month=lookup if lookup != month else None)
        except (RuntimeError, httpx.HTTPError, ValueError, TypeError, KeyError):
            continue
    return None


async def ads(ml, site, day, gross, warnings):
    advertiser = advertising.ADVERTISER_BY_SELLER[STORES[site][0]]
    if site == "MLB":
        accounts = (await ml.get("/advertising/advertisers", {"product_id": "PADS"}))["advertisers"]
        if not isinstance(accounts, list) or any(not isinstance(a, dict) for a in accounts):
            raise ValueError("invalid advertisers")
        matches = [a["advertiser_id"] for a in accounts if a["site_id"] == site]
        if advertiser not in matches:
            advertiser = matches[0] if len(matches) == 1 else None
    if not advertiser:
        raise Failure(404, "advertiser_not_configured", "该店铺推广账户暂缺")
    path = f"/marketplace/advertising/{API_SITE.get(site, site)}/advertisers/{advertiser}/product_ads/ads/search"
    keys = (*advertising.AD_METRIC_KEYS, "ctr", "roas", "units_quantity")
    params = dict(date_from=str(day), date_to=str(day), metrics=",".join(keys),
                  metrics_summary="true", offset=0, limit=50)
    rows = []
    summary = None
    while True:
        page = await ml.get(path, params)
        if summary is None:
            summary = page["metrics_summary"]
        batch = page["results"]
        if not isinstance(summary, dict) or not isinstance(batch, list) or any(
            not isinstance(row, dict) or not row.get("item_id") or not isinstance(row.get("metrics"), dict)
            for row in batch
        ):
            raise ValueError("invalid advertising response")
        count = total(page)
        rows.extend(batch)
        if len(rows) == count:
            break
        if not batch or len(rows) > count:
            raise ValueError("incomplete advertising page")
        params["offset"] = len(rows)
    unique = advertising._dedupe_ad_items(rows)
    try:
        advertising._validate_metrics_summary(unique, summary, advertiser)
        for key in (*advertising.AD_METRIC_KEYS, "units_quantity"):
            values = [row["metrics"].get(key) for row in unique]
            if summary.get(key) is not None and (any(v is None for v in values) or
                    not math.isclose(sum(values), summary[key], rel_tol=1e-6, abs_tol=0.05)):
                raise ValueError("incomplete item metrics")
    except (TypeError, ValueError, RuntimeError) as exc:
        raise Failure(502, "ads_reconcile_mismatch", "推广明细与官方汇总无法核对") from exc
    metrics = {k: summary.get(k) for k in ("cost", "clicks", "prints", "ctr", "roas",
                                           "total_amount", "direct_amount", "units_quantity")}
    for k, value in metrics.items():
        if value is None:
            warnings.append(f"推广指标 {k} 暂缺")
        elif not math.isfinite(value):
            raise ValueError("invalid metric")
    cost = metrics["cost"]
    return dict(advertiser_id=advertiser, data_ready=cost is not None, metrics=metrics,
                sales_gross=gross, acoas=float(cost)/float(gross) if cost is not None and gross else None)


async def report(request, auth, is_ads):
    args = request.query_params
    site, seller, raw = args.get("site"), args.get("seller_id"), args.get("date")
    try:
        try:
            auth(request.headers.get("authorization"))
        except HTTPException as exc:
            raise Failure(exc.status_code, "unauthorized" if exc.status_code == 401 else "service_unavailable",
                          "服务鉴权失败") from exc
        if site not in STORES or seller != str(STORES[site][0]):
            raise Failure(400, "invalid_params", "站点与店铺编号不匹配")
        seller, label, currency = STORES[site]
        zone = ZoneInfo(ZONES[seller])
        timestamp = now()
        today = timestamp.astimezone(zone).date()
        try:
            day = today-DAY if raw is None else Date.fromisoformat(raw)
            if (raw is not None and raw != str(day)) or day >= today:
                raise ValueError()
            top = int(args.get("top_n", 3))
            corrections = int(args.get("correction_days", 7))
            if not 1 <= top <= 10 or not 1 <= corrections <= 14:
                raise ValueError()
            since = day if is_ads else min(day.replace(day=1), day-max(7, corrections)*DAY)
        except (ValueError, OverflowError):
            raise Failure(400, "invalid_params", "日期或日报参数超出允许范围")
        raw = str(day)
        if is_ads and timestamp.astimezone(TAIPEI).hour < 21:
            raise Failure(425, "data_not_ready", "推广数据北京时间 21:00 后可查")
        start, end = midnight(day, zone), midnight(day+DAY, zone)
        token, rows = await asyncio.to_thread(read_cache, seller, midnight(since, zone), end, timestamp.timestamp())
        current, history, items, latest = aggregate(rows, seller, day, since, currency)
        warnings = []
        result = dict(status="ok", seller_id=seller, site_id=site, api_site_id=API_SITE.get(site, site),
                      store_label=label, currency=currency,
                      timezone=zone.key, date=raw, generated_at=timestamp.isoformat(),
                      generated_at_taipei=timestamp.strftime("%Y-%m-%d %H:%M"), warnings=warnings)
        async with httpx.AsyncClient(base_url="https://api.mercadolibre.com", timeout=20,
                headers={"Authorization": f"Bearer {token[0]}", "api-version": "2"}) as client:
            ml = Mercado(client)
            live = await live_total(ml, site, seller, start, end)
            valid = current["orders"]
            cached = valid + current["cancelled_orders"]  # 平台 /orders/search 的总数含当天已取消订单
            if live != cached:
                raise Failure(409, "cache_incomplete", "实时订单数与缓存订单数不一致",
                              dict(live_total=live, cache_valid=valid, cache_total=cached))
            if is_ads:
                result.update(await ads(ml, site, day, current["gross_sales"], warnings))
            else:
                try:
                    after_sales = await claims(ml, seller, API_SITE.get(site, site), start, end)
                except (Failure, httpx.HTTPError, ValueError, KeyError, TypeError):
                    after_sales = None
                    warnings.append("售后数据暂缺")
                def comparison(d):
                    return {"date": str(d), **{k: history[d][k] for k in totals()}}
                first = day.replace(day=1)
                mtd = {k: sum(bucket[k] for d, bucket in history.items() if first <= d <= day) for k in totals()}
                rate = await fx(day, currency)
                if rate is None:
                    warnings.append("本月与上月均无可用汇率")
                result.update(basis="date_closed", window={"from": start, "to": end}, day=current,
                    top_items=items[:top], claims=after_sales, fx=rate,
                    compare=dict(prev_day=comparison(day-DAY), same_day_last_week=comparison(day-7*DAY)),
                    mtd={"from": str(first), "to": raw, "days": day.day, **mtd},
                    corrections=[{"date": str(day-i*DAY), **history[day-i*DAY]} for i in range(2, corrections+1)])
            result["source"] = dict(cache_orders=cached, live_total=live,
                cache_complete=True, ml_calls=ml.calls,
                cache_last_event_at=datetime.fromtimestamp(latest, TAIPEI).isoformat() if latest else None,
                token_expires_at=datetime.fromtimestamp(token[1], TAIPEI).isoformat())
        return result
    except Failure as exc:
        error = exc
    except (sqlite3.Error, OSError, httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError, ArithmeticError):
        error = Failure(502, "upstream_error", "缓存或上游数据无法核实")
    return JSONResponse(dict(status="error", seller_id=seller, date=raw, error=error.error),
                        status_code=error.status, headers=error.headers)


def router(auth):
    routes = APIRouter()

    @routes.get("/report/ml-daily-sales")
    async def sales_report(request: Request):
        return await report(request, auth, False)

    @routes.get("/report/ml-daily-ads")
    async def ads_report(request: Request):
        return await report(request, auth, True)

    return routes
