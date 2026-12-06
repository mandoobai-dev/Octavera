from octavera.livestore import LiveStore
from octavera.providers import ProviderRequest, ProviderResponse, ProviderRouter, RateLimited
from octavera.usage import UsageCounter, limits_from_env, utc_day


class Fake:
    def __init__(self, name):
        self.name, self.model, self.calls = name, "m", 0

    def generate(self, request, timeout_s):
        self.calls += 1
        return ProviderResponse(provider=self.name, text="ok", model="m", input_tokens=1, output_tokens=1)


def req():
    return ProviderRequest(manager="cto", idea_text="a water reminder app", instruction="rate")


def test_defaults_and_env():
    lim, m = limits_from_env({})
    assert lim["openrouter"]["requests"] == 50 and m == 0.1
    lim, m = limits_from_env({"DAILY_LIMITS": '{"gemini":{"requests":10}}', "DAILY_STOP_MARGIN": "0.2"})
    assert lim["gemini"]["requests"] == 10 and m == 0.2
    assert limits_from_env({"DAILY_LIMITS": "not json"})[0]["openrouter"]["requests"] == 50


def test_stops_before_the_limit_and_falls_back():
    a, b = Fake("a"), Fake("b")
    u = UsageCounter(None, {"a": {"requests": 10}}, 0.1)  # stops at 9
    r = ProviderRouter(providers=[a, b], usage=u)
    for _ in range(12):
        r.generate(req())
    assert a.calls == 9 and b.calls == 3
    assert u.snapshot(["a", "b"])["providers"]["a"]["stopped"] is True
    assert u.snapshot(["a", "b"])["providers"]["b"]["limit_requests"] is None


def test_all_stopped_raises_with_reason():
    from octavera.providers import AllProvidersUnavailable
    a = Fake("a")
    r = ProviderRouter(providers=[a], usage=UsageCounter(None, {"a": {"requests": 1}}, 0.0))
    r.generate(req())
    try:
        r.generate(req())
        assert False
    except AllProvidersUnavailable as e:
        assert "daily stop" in str(e)


def test_counter_persists_in_store_and_new_day_resets(tmp_path):
    st = LiveStore(tmp_path / "t.db")
    t = [1_800_000_000.0]
    u = UsageCounter(st, {"a": {"requests": 4}}, 0.0, now=lambda: t[0])
    u.add("a"); u.add("a")
    assert UsageCounter(st, {}, 0, now=lambda: t[0]).used("a")[0] == 2  # a new object sees it
    t[0] += 86400
    assert u.used("a") == (0, 0) and utc_day(t[0]) != utc_day(t[0] - 86400)


def test_failed_calls_count():
    class Bad(Fake):
        def generate(self, request, timeout_s):
            self.calls += 1
            raise RateLimited("429")
    a, b = Bad("a"), Fake("b")
    u = UsageCounter(None, {}, 0.1)
    ProviderRouter(providers=[a, b], usage=u).generate(req())
    assert u.used("a")[0] == 1 and u.used("b")[0] == 1
