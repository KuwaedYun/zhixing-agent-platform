from app.supervisor import route_deterministic


def test_supervisor_routes_three_business_intents():
    assert route_deterministic("公司 VPN 怎么连接？") == "knowledge"
    assert route_deterministic("查询我最近的订单状态") == "business"
    assert route_deterministic("帮我创建一个网络故障工单") == "ticket"


def test_unknown_intent_uses_ambiguous_marker():
    assert route_deterministic("帮我看看这个事情") == "ambiguous"
