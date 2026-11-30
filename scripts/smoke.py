"""Executable integration checks. Uses dev accounts; never prints or saves tokens."""
import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--stage", choices=["infra","customer","inventory","all"], default="all")
parser.add_argument("--gateway", default=os.getenv("API_URL", "http://localhost:8888"))
args = parser.parse_args()

def http(method, url, token=None, data=None, form=False, expected=(200,)):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            status, raw = res.status, res.read().decode()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read().decode()
    if status not in expected:
        raise AssertionError(f"{method} {url}: expected {expected}, got {status}: {raw[:700]}")
    return json.loads(raw) if raw and raw[0] in "[{" else raw

def token(user, client_id="sdia-dev-cli"):
    return http("POST","http://localhost:8080/realms/sdia/protocol/openid-connect/token",data={
        "grant_type":"password","client_id":client_id,"username":user,"password":user},form=True)["access_token"]

def wait(read, predicate=lambda v: bool(v), seconds=45):
    deadline = time.monotonic()+seconds
    last = None
    while time.monotonic()<deadline:
        try:
            last=read()
            if predicate(last):
                return last
        except (AssertionError,urllib.error.URLError):
            pass
        time.sleep(0.4)
    raise AssertionError(f"Projection did not converge: {last}")

if args.stage == "infra":
    assert http("GET","http://localhost:8024/actuator/health")["status"] == "UP"
    assert http("GET","http://localhost:8080/realms/sdia/.well-known/openid-configuration")["issuer"] == "http://localhost:8080/realms/sdia"
    assert token("admin") and token("client")
    print("PASS infrastructure: Axon health, OIDC issuer, both demo logins")
    raise SystemExit()

admin, client = token("admin"), token("client")
base = args.gateway if args.stage == "all" else ("http://localhost:8081" if args.stage == "customer" else "http://localhost:8082")
def api(method,path,data=None,who=admin,expected=(200,)):
    return http(method,base+path,who,data,expected=expected)
if args.stage == "all":
    wrong_audience = token("admin", "admin-cli")
    api("GET", "/api/products", who=wrong_audience, expected=(401,))
    parts = admin.split(".")
    parts[2] = ("A" if parts[2][0] != "A" else "B") + parts[2][1:]
    api("GET", "/api/products", who=".".join(parts), expected=(401,))
    for port in (8081,8082,8083,8084,8761,9999,8888):
        assert http("GET", f"http://localhost:{port}/v3/api-docs")["openapi"].startswith("3.")
    print("PASS security/docs: wrong audience and tampered signature rejected; all 7 OpenAPI endpoints work")
def created(path,data,who=admin):
    receipt=api("POST",path,data,who,(202,))
    return wait(lambda:api("GET",path+"/"+receipt["id"],who=who))
stamp = dt.datetime.now(dt.timezone.utc).strftime("%H%M%S")
customer=None
if args.stage in ("customer","all"):
    api("GET","/api/customers",who=None,expected=(401,))
    customer=created("/api/customers",dict(name="Test "+stamp,address="Casablanca",email="test@sdia.local",phone="0600000000"))
    update=dict(name="Mustapha "+stamp,address="Mohammedia",email="updated@sdia.local",phone="0611111111")
    api("PUT","/api/customers/"+customer["id"],update,expected=(202,))
    wait(lambda:api("GET","/api/customers/"+customer["id"]),lambda v:v["email"]=="updated@sdia.local")
    api("GET","/api/customers/"+customer["id"],who=client,expected=(403,))
    mine=api("GET","/api/customers/me",who=client,expected=(200,404))
    if not isinstance(mine,dict) or "id" not in mine:
        receipt=api("POST","/api/customers/me",dict(name="Client SDIA",address="Casablanca",email="client@sdia.local",phone="0622222222"),who=client,expected=(202,))
        mine=wait(lambda:api("GET","/api/customers/me",who=client))
    assert all(v["id"]==mine["id"] for v in api("GET","/api/customers",who=client))
    print("PASS customers: create, projection, update, own profile, privacy, anonymous 401")
if args.stage=="customer":
    raise SystemExit()

if args.stage in ("inventory","all"):
    api("POST","/api/categories",dict(name="Forbidden",description="Client cannot write catalogue"),who=client,expected=(403,))
    category=created("/api/categories",dict(name="Périphériques "+stamp,description="Tests de démonstration"))
    product=created("/api/products",dict(name="Clavier "+stamp,price=100,stockQuantity=5,categoryId=category["id"]))
    product2=created("/api/products",dict(name="Souris "+stamp,price=50,stockQuantity=1,categoryId=category["id"]))
    assert product["state"]=="AVAILABLE"
    assert any(v["id"]==product["id"] for v in api("GET","/api/products?categoryId="+category["id"]))
    api("PUT","/api/products/"+product2["id"]+"/state",{"state":"IN_PRODUCTION"},expected=(202,))
    wait(lambda:api("GET","/api/products/"+product2["id"]),lambda v:v["state"]=="IN_PRODUCTION")
    api("PUT","/api/products/"+product2["id"]+"/state",{"state":"AVAILABLE"},expected=(202,))
    wait(lambda:api("GET","/api/products/"+product2["id"]),lambda v:v["state"]=="AVAILABLE")
    print("PASS inventory: category/product creation, filtering, state changes, CLIENT 403")
if args.stage=="inventory":
    raise SystemExit()

delivery=(dt.date.today()+dt.timedelta(days=5)).isoformat()
def order(lines,customer_id=customer["id"],who=admin):
    return created("/api/orders",dict(customerId=customer_id,deliveryDate=delivery,deliveryAddress="Casablanca",lines=lines),who)
def line(p,quantity,discount=0):
    return dict(productId=p["id"],quantity=quantity,discount=discount)
def status(order_id,new):
    api("PUT","/api/orders/"+order_id+"/status",{"status":new},expected=(202,))
    return wait(lambda:api("GET","/api/orders/"+order_id),lambda v:v["status"]==new)
def activate(o):
    api("POST","/api/orders/"+o["id"]+"/activate",expected=(202,))
    return wait(lambda:api("GET","/api/orders/"+o["id"]),lambda v:v["status"]=="ACTIVATED")
o=order([line(product,2,0.1)])
assert o["total"]==180
activate(o)
wait(lambda:api("GET","/api/products/"+product["id"]),lambda v:v["stockQuantity"]==3)
api("PUT","/api/orders/"+o["id"]+"/status",{"status":"SHIPPED"},expected=(400,409))
for next_status in ("IN_PREPARATION","SHIPPED","DELIVERED"):
    status(o["id"],next_status)
api("POST","/api/orders/"+o["id"]+"/abandon",expected=(400,409))
api("GET","/api/orders/"+o["id"],who=client,expected=(403,))
print("PASS orders: price snapshot, discount total, activation, decrement, lifecycle, privacy")

bad=order([line(product,1),line(product2,2)])
api("POST","/api/orders/"+bad["id"]+"/activate",expected=(202,))
failed=wait(lambda:api("GET","/api/orders/"+bad["id"]),lambda v:bool(v["activationFailure"]) and not v["activationPending"])
assert failed["status"]=="CREATED"
wait(lambda:api("GET","/api/products/"+product["id"]),lambda v:v["stockQuantity"]==3)
api("POST","/api/products/"+product2["id"]+"/restock",{"quantity":3},expected=(202,))
wait(lambda:api("GET","/api/products/"+product2["id"]),lambda v:v["stockQuantity"]==4)
activate(bad)
api("POST","/api/orders/"+bad["id"]+"/abandon",expected=(202,))
wait(lambda:api("GET","/api/orders/"+bad["id"]),lambda v:v["status"]=="ABANDONED")
wait(lambda:api("GET","/api/products/"+product["id"]),lambda v:v["stockQuantity"]==3)
wait(lambda:api("GET","/api/products/"+product2["id"]),lambda v:v["stockQuantity"]==4)
print("PASS saga: partial refusal, compensation, retry, abandon restores all reservations")

own=order([line(product,1)],mine["id"],client)
api("PUT","/api/orders/"+own["id"]+"/status",{"status":"IN_PREPARATION"},who=client,expected=(403,))
api("POST","/api/orders/"+own["id"]+"/activate",who=client,expected=(202,))
wait(lambda:api("GET","/api/orders/"+own["id"],who=client),lambda v:v["status"]=="ACTIVATED")
api("POST","/api/orders/"+own["id"]+"/abandon",who=client,expected=(202,))
assert all(v["customerId"]==mine["id"] for v in api("GET","/api/orders",who=client))
print("PASS CLIENT: own order creation/activation/abandon, fulfillment denied, filtered queries")

windows=wait(lambda:api("GET","/api/analytics/windows"),lambda rows:sum(v["count"] for v in rows)>=3,seconds=60)
assert all(v["end"]-v["start"]==5000 for v in windows)
api("GET","/api/analytics/windows",who=client,expected=(403,))
req=urllib.request.Request(base+"/api/analytics/stream",headers={"Authorization":"Bearer "+admin})
with urllib.request.urlopen(req,timeout=15) as stream:
    assert "text/event-stream" in stream.headers["Content-Type"]
    for _ in range(20):
        if stream.readline().decode().startswith("event:windows"):
            break
    else:
        raise AssertionError("SSE windows event not received")
print("PASS analytics: real Kafka totals, 5-second windows, SSE, access control")
print("ALL INTEGRATION CHECKS PASSED")

