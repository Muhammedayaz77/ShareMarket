from backend.app.services.angel_one import AngelOneService


class FakeSmartApiClient:
    def getMarketData(self, mode, exchange_tokens):
        return {"status": True, "data": [{"symboltoken": "3045"}]}

    def getCandleData(self, params):
        return {"status": True, "data": []}

    def placeOrder(self, order_params):
        return {"status": True, "data": {"orderid": "ORDER-123"}}

    def orderBook(self):
        return {"status": True, "data": []}


def test_broker_operations_write_correlated_request_and_response(monkeypatch):
    service = AngelOneService()
    service._client = FakeSmartApiClient()
    requests = []
    responses = []

    def record_request(operation, payload=None):
        event_id = f"event-{len(requests) + 1}"
        requests.append((event_id, operation, payload))
        return event_id

    def record_response(event_id, operation, **kwargs):
        responses.append((event_id, operation, kwargs))

    monkeypatch.setattr("backend.app.services.angel_one.api_audit_logger.request", record_request)
    monkeypatch.setattr("backend.app.services.angel_one.api_audit_logger.response", record_response)

    service.market_quote("LTP", {"NSE": ["3045"]})
    service.historical_candles({"exchange": "NSE", "symboltoken": "3045"})
    result = service.place_order({"tradingsymbol": "SBIN-EQ", "quantity": 1})
    service.order_book()

    assert result["order_id"] == "ORDER-123"
    assert [item[1] for item in requests] == [
        "getMarketData", "getCandleData", "placeOrder", "orderBook"
    ]
    assert [item[1] for item in responses] == [
        "getMarketData", "getCandleData", "placeOrder", "orderBook"
    ]
    assert [item[0] for item in requests] == [item[0] for item in responses]
    assert all(item[2]["success"] is True for item in responses)


def test_broker_api_exception_is_logged_before_reraising(monkeypatch):
    class FailingClient:
        def getMarketData(self, mode, exchange_tokens):
            raise TimeoutError("Angel One request timed out")

    service = AngelOneService()
    service._client = FailingClient()
    captured = {}

    monkeypatch.setattr(
        "backend.app.services.angel_one.api_audit_logger",
        type("LoggerStub", (), {
            "request": staticmethod(lambda operation, payload=None: "event-failure"),
            "response": staticmethod(lambda event_id, operation, **kwargs: captured.update({
                "event_id": event_id, "operation": operation, **kwargs
            })),
        })(),
    )

    try:
        service.market_quote("LTP", {"NSE": ["3045"]})
    except TimeoutError:
        pass
    else:
        raise AssertionError("Expected broker timeout to be re-raised")

    assert captured["event_id"] == "event-failure"
    assert captured["operation"] == "getMarketData"
    assert captured["success"] is False
    assert "timed out" in captured["error"]
