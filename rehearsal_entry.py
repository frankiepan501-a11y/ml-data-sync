from app.main import app
# Rehearsal only: preserve DB initialization, suppress restored intake queue work.
app.router.on_startup = [f for f in app.router.on_startup if f.__name__ != 'start_worker']
