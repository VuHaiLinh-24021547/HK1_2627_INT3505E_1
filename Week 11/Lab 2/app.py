from uetshop_sdk import APIError, UetShopClient

c = UetShopClient(api_key="sk_test_123")
try:
    print(c.pricing())
except APIError as e:
    print(e.status, e.code)