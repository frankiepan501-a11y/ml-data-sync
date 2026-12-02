"""Exercise the normal HTTP routes with synthetic SQLite data and no network."""
from contextlib import ExitStack
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import httpx
from app import daily_report as dr
from app.main import app


class DailyReportTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.stack = self.enterContext(ExitStack())
        self.clock = datetime(2026, 11, 30, 21, tzinfo=dr.TAIPEI)
        self.stack.enter_context(patch.object(dr, "now", side_effect=lambda: self.clock))
        self.auth = self.id()
        self.stack.enter_context(patch.dict(os.environ, SERVICE_AUTH_TOKEN=self.auth))
        folder = self.stack.enter_context(tempfile.TemporaryDirectory())
        path = Path(folder) / "mock.sqlite"
        self.stack.enter_context(patch.object(dr.db, "DB_PATH", str(path)))
        self.conn = sqlite3.connect(path)
        self.stack.callback(self.conn.close)
        self.conn.executescript("""
            CREATE TABLE tokens(user_id INTEGER, access_token TEXT, expires_at INTEGER);
            CREATE TABLE ml_order_cache(seller_id INTEGER, date_closed TEXT, payload TEXT, fetched_at INTEGER);
            CREATE TABLE ml_shipping_cache(shipment_id INTEGER, seller_id INTEGER, payload TEXT);
        """)
        for seller, _, _ in dr.STORES.values():
            self.conn.execute("INSERT INTO tokens VALUES(?,?,?)", (dr.TOKEN_USER.get(seller, seller), self.auth, self.clock.timestamp()+3600))
        self.conn.commit()
        self.requests = []
        self.live = 0
        self.live_results = None
        self.cbt_packs = []
        self.reply = {}
        self.ad_summary = dict.fromkeys((*dr.advertising.AD_METRIC_KEYS, "units_quantity"), 0)
        self.ad_summary.update(cost=4, prints=10, clicks=1, ctr=10, roas=0)
        self.ad_rows = [dict(item_id="mock", campaign_id=1, ad_group_id=2, metrics=dict(self.ad_summary))]*2
        self.api = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://mock")
        self.addAsyncCleanup(self.api.aclose)
        factory = httpx.AsyncClient
        self.stack.enter_context(patch.object(dr.httpx, "AsyncClient",
            side_effect=lambda **kw: factory(transport=httpx.MockTransport(self.upstream), **kw)))
        self.stack.enter_context(patch.dict(dr.lingxing._fx_cache, clear=True))
        self.stack.enter_context(patch.dict(dr.lingxing._token_cache, token=None, expires_at=0))

    def upstream(self, request):
        path = request.url.path
        self.requests.append(request)
        if path in self.reply:
            return self.reply[path]
        if path == "/marketplace/orders/search":
            packs = self.cbt_packs
            body = {"paging": {"total": len(packs)}, "results": packs[int(request.url.params["offset"]):][:50]}
        elif path == "/orders/search":
            rows = self.live_results
            if rows is None:
                start = request.url.params.get("order.date_closed.from")
                rows = [{"id": i, "date_closed": start} for i in range(self.live)]
            off, limit = int(request.url.params.get("offset") or 0), int(request.url.params.get("limit") or 50)
            body = {"paging": {"total": len(rows)}, "results": rows[off:off + limit]}
        elif path.endswith("/claims/search"):
            body = {"paging": {"total": 1}, "data": [{"type": "returns"}]}
        elif path == "/advertising/advertisers":
            body = {"advertisers": [{"site_id": "MLB", "advertiser_id": 123}]}
        elif path.endswith("/ads/search"):
            body = dict(results=self.ad_rows, metrics_summary=self.ad_summary, paging={"total": len(self.ad_rows)})
        else:
            self.fail(f"Unexpected GET {path}")
        return httpx.Response(200, json=body)

    def order(self, site, closed, status="paid", logistic=None):
        seller = dr.STORES[site][0]
        shipment = self.conn.total_changes+1
        payload = dict(date_closed=closed, status=status, shipping={"id": shipment},
            order_items=[dict(quantity=2, unit_price=3.5, item={"id": "mock", "title": "item", "seller_sku": "sku"})])
        self.conn.execute("INSERT INTO ml_order_cache VALUES(?,?,?,?)", (seller, closed, json.dumps(payload), 1))
        if logistic:
            self.conn.execute("INSERT INTO ml_shipping_cache VALUES(?,?,?)",
                              (shipment, seller, json.dumps({"logistic_type": logistic})))
        self.conn.commit()

    async def get(self, route="sales", site="MLM", **args):
        params = dict(site=site, seller_id=dr.STORES[site][0], date="2026-11-29")
        params.update(args)
        return await self.api.get("/report/ml-daily-"+route, params=params,
                                  headers={"Authorization": "Bearer "+self.auth})

    async def test_site_days_and_statuses(self):
        for site, first, before, offset in [
            ("MLM", "2026-11-29T02:00:00-04:00", "2026-11-29T01:59:59-04:00", "-06:00"),
            ("MLB", "2026-11-28T23:00:00-04:00", "2026-11-28T22:59:59-04:00", "-03:00")]:
            self.order(site, before)
            self.order(site, first, logistic="fulfillment")
            self.order(site, first, "partially_refunded")
            self.order(site, first, "cancelled")
            self.live = 3
            res = await self.get(site=site)
            self.assertEqual(res.status_code, 200, res.text)
            data = res.json()
            self.assertEqual(data["window"]["from"], "2026-11-29T00:00:00.000"+offset)
            self.assertEqual(self.requests[-2].url.params["order.date_closed.to"], data["window"]["to"])
            day = data["day"]
            self.assertEqual((day["orders"], day["units"], day["gross_sales"]), (2, 4, 14))
            self.assertEqual((day["cancelled_orders"], day["cancelled_amount"], day["partially_refunded_orders"]), (1, 7, 1))
            self.assertEqual(day["fulfillment"]["full"]["orders"], 1)
            self.assertEqual(day["fulfillment"]["unknown"]["orders"], 1)
            self.assertEqual(data["compare"]["prev_day"]["orders"], 1)
            self.assertEqual(data["mtd"]["orders"], 3)
            self.assertEqual(data["top_items"][0]["units"], 4)
            self.assertEqual(data["claims"]["return_count"], 1)
            claim = next(r for r in self.requests if r.url.path.endswith("/claims/search")).url.params
            self.assertEqual((claim["site_id"], claim["players.role"], claim["players.user_id"]), (site, "respondent", str(dr.STORES[site][0])))
            self.assertEqual(claim["range"], f"date_created:after:{data['window']['from']},before:{data['window']['to']}")
            self.assertEqual(data["source"]["cache_orders"], 3)
            self.requests.clear()
            self.assertEqual(len(data["corrections"]), 6)
            self.assertIsNone(data["fx"])

    async def test_invalid_and_auth(self):
        for args in (dict(seller_id=1), dict(date="2026-11-30"), dict(date="bad"), dict(top_n=11), dict(correction_days=15)):
            response = await self.get(**args)
            self.assertEqual(response.status_code, 400)
            self.assertFalse(response.json()["error"]["retryable"])
        response = await self.api.get("/report/ml-daily-ads")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json()["error"]["retryable"])
        self.assertEqual(self.requests, [])

    async def test_expiry_or_missing_no_calls(self):
        for sql in ("UPDATE tokens SET expires_at=0", "DELETE FROM tokens"):
            self.conn.execute(sql)
            self.conn.commit()
            for route in ("ads", "sales"):
                response = await self.get(route)
                self.assertEqual(response.status_code, 503)
                self.assertTrue(response.json()["error"]["retryable"])
        self.assertEqual(self.requests, [])

    async def test_missing_date_closed(self):
        self.order("MLB", None)
        response = await self.get(site="MLB")
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"]["code"], "order_missing_date_closed")

    async def test_incomplete(self):
        self.live = 1
        for route in ("sales", "ads"):
            response = await self.get(route)
            self.assertEqual(response.status_code, 409)
            error = response.json()["error"]
            self.assertTrue(error["retryable"])
            self.assertEqual(error["detail"], dict(live_total=1, cache_valid=0, cache_total=0))

    async def test_auth_and_throttle_single_attempt(self):
        for status, expected in [(401, 502), (403, 502), (429, 503)]:
            self.reply["/orders/search"] = httpx.Response(status, headers={"Retry-After": "30"})
            self.requests.clear()
            response = await self.get()
            self.assertEqual(response.status_code, expected)
            self.assertEqual(len(self.requests), 1)
            if status == 429:
                self.assertEqual(response.headers["Retry-After"], "30")

    async def test_optional_sources(self):
        self.reply["/post-purchase/v1/claims/search"] = httpx.Response(500)
        dr.lingxing._fx_cache["2026-10"] = dict(MXN=0.35, _expires_at=self.clock.timestamp()+60000000)
        data = (await self.get()).json()
        self.assertEqual(data["fx"]["fallback_month"], "2026-10")
        self.assertIsNone(data["claims"])
        self.assertTrue(data["warnings"])

    async def test_cbt_store_uses_parent_token_and_marketplace_packs(self):
        first = "2026-11-29T10:18:15.000-04:00"
        self.order("CBT", first)
        self.order("CBT", first)
        self.order("CBT", first, "cancelled")
        self.order("CBT", "2026-11-29T01:59:59-04:00")
        self.cbt_packs = [{"id": 1, "orders": [{"id": 11}, {"id": 12}]}, {"id": 2, "orders": [{"id": 13}]}]
        res = await self.get(site="CBT")
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual((data["site_id"], data["api_site_id"], data["currency"]), ("CBT", "MLM", "USD"))
        self.assertEqual((data["day"]["orders"], data["day"]["cancelled_orders"]), (2, 1))
        self.assertEqual(data["source"]["live_total"], 3)
        search = next(r for r in self.requests if r.url.path == "/marketplace/orders/search").url.params
        self.assertEqual((search["seller"], search["date_closed.from"]), ("1502236229", "2026-11-29T00:00:00.000-06:00"))
        self.assertNotIn("order.date_closed.from", search)
        claim = next(r for r in self.requests if r.url.path.endswith("/claims/search")).url.params
        self.assertEqual(claim["site_id"], "MLM")
        self.assertFalse(any(r.url.path == "/orders/search" for r in self.requests))
        self.cbt_packs = self.cbt_packs[:1]
        res = await self.get(site="CBT")
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.json()["error"]["detail"], dict(live_total=2, cache_valid=2, cache_total=3))
        self.requests.clear()
        self.cbt_packs = [{"id": 1, "orders": [{"id": 11}, {"id": 12}]}, {"id": 2, "orders": [{"id": 13}]}]
        res = await self.get("ads", site="CBT")
        self.assertEqual(res.status_code, 200, res.text)
        ads = [r for r in self.requests if r.url.path.endswith("/ads/search")]
        self.assertTrue(ads and ads[0].url.path == "/marketplace/advertising/MLM/advertisers/501915/product_ads/ads/search")

    async def test_ads_gate_and_mlb_discovery(self):
        self.clock = self.clock.replace(hour=20, minute=59)
        response = await self.get("ads")
        self.assertEqual(response.status_code, 425)
        self.assertTrue(response.json()["error"]["retryable"])
        self.assertEqual(self.requests, [])
        self.clock = self.clock.replace(hour=21, minute=0)
        for site in ("MLB", "MLM"):
            self.order(site, "2026-11-29T12:00:00-04:00")
            self.live = 1
            response = await self.get("ads", site=site)
            self.assertEqual(response.status_code, 200, response.text)
            data = response.json()
            self.assertEqual(data["metrics"]["cost"], 4)
            self.assertEqual(data["sales_gross"], 7)
            self.assertEqual(data["acoas"], 4/7)
            self.assertTrue(data["data_ready"])
            self.assertEqual(self.requests[-1].url.params["date_from"], self.requests[-1].url.params["date_to"])

    async def test_ads_unavailable_and_reconcile(self):
        path = "/advertising/advertisers"
        self.reply[path] = httpx.Response(200, json={"advertisers": []})
        response = await self.get("ads", site="MLB")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.json()["error"]["retryable"])
        self.reply[path] = httpx.Response(500)
        response = await self.get("ads", site="MLB")
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("metrics", response.json())
        self.ad_summary["cost"] = 5
        response = await self.get("ads")
        self.assertEqual(response.json()["error"]["code"], "ads_reconcile_mismatch")
        for cost in (None, 0):
            self.ad_summary["cost"] = self.ad_rows[0]["metrics"]["cost"] = cost
            data = (await self.get("ads")).json()
            self.assertEqual(data["metrics"]["cost"], cost)
            self.assertEqual(data["data_ready"], cost is not None)

    async def test_last_microsecond_and_next_midnight(self):
        self.order("MLB", "2026-11-29T23:59:59.999999-03:00")
        self.order("MLB", "2026-11-30T00:00:00-03:00")
        self.live = 1
        data = (await self.get(site="MLB")).json()
        self.assertEqual(data["day"]["orders"], 1)

    async def test_erp_token_never_acquired(self):
        with patch.object(dr.lingxing, "_get_token", side_effect=AssertionError("unexpected renewal")):
            self.assertIsNone((await self.get()).json()["fx"])

    async def test_live_total_excludes_next_day_spillover(self):
        # 11/30 本土3店：官方搜索多带回次日 0–1 点付款的 2 单，不应再报 cache_incomplete
        self.clock = datetime(2026, 12, 1, 23, tzinfo=dr.TAIPEI)
        self.conn.execute('UPDATE tokens SET expires_at=?', (self.clock.timestamp()+3600,))
        self.conn.commit()
        day = [
            "2026-11-30T08:47:55.000-04:00",
            "2026-11-30T11:39:19.000-04:00",
            "2026-11-30T16:51:50.000-04:00",
            "2026-11-30T17:58:39.000-04:00",
            "2026-11-30T18:41:34.000-04:00",
            "2026-11-30T21:38:01.000-04:00",
            "2026-11-30T21:58:30.000-04:00",
            "2026-12-01T00:09:15.000-04:00",
        ]
        spill = [
            dict(id=2000019910117656, date_closed="2026-12-01T02:34:24.000-04:00", status="paid"),
            dict(id=2000019910208010, date_closed="2026-12-01T02:58:24.000-04:00", status="paid"),
        ]
        for closed in day:
            self.order("MLM", closed)
        self.live_results = [dict(id=i, date_closed=closed, status="paid") for i, closed in enumerate(day, 1)] + spill
        res = await self.get(site="MLM", date="2026-11-30")
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(data["day"]["orders"], 8)
        self.assertEqual(data["source"]["live_total"], 8)
        self.assertEqual(data["source"]["cache_orders"], 8)
        # 缓存真缺 1 单时，即使官方多带次日单，仍应 409
        self.conn.execute("DELETE FROM ml_order_cache WHERE date_closed=?", (day[-1],))
        self.conn.commit()
        res = await self.get(site="MLM", date="2026-11-30")
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.json()["error"]["detail"], dict(live_total=8, cache_valid=7, cache_total=7))

    async def test_bad_optional_and_advertising_pages(self):
        self.reply["/post-purchase/v1/claims/search"] = httpx.Response(200, json={"paging": {"total": 1}, "data": [None]})
        self.assertIsNone((await self.get()).json()["claims"])
        self.ad_rows = [None]
        response = await self.get("ads")
        self.assertEqual(response.status_code, 502)
        self.assertTrue(response.json()["error"]["retryable"])

