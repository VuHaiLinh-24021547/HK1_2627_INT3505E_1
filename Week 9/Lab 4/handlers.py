def v1_create_order(body):
    return {"version": "v1", "status": "created", "order": body}


def v2_create_order(body):
    return {"version": "v2", "status": "created", "order": body}