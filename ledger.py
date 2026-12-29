import json, time, urllib.request

def ask(role, prompt, fields):
    schema = {"type":"object","additionalProperties":False,"required":list(fields),
              "properties":{k:{"type":v} for k,v in fields.items()}}
    body = dict(model="ledger",messages=[dict(role="user",content=role+"\n"+prompt+"\nReturn compact JSON only. No explanation.")],
                seed=42,temperature=0,max_tokens=100,cache_prompt=False,
                response_format={"type":"json_schema","json_schema":{"name":"result","schema":schema}})
    start=time.perf_counter()
    req=urllib.request.Request("http://127.0.0.1:18947/v1/chat/completions",
        json.dumps(body).encode(),{"Content-Type":"application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=90) as r:
        a=json.load(r)
    choice=a["choices"][0]
    raw=choice["message"]["content"] or ""
    try:
        output=json.loads(raw) if choice["finish_reason"]=="stop" else {}
    except ValueError:
        output={}
    return dict(role=role,prompt=body["messages"][0]["content"],output=output,raw=raw,finish=choice["finish_reason"],
                usage=a["usage"], seconds=time.perf_counter()-start, request_id=a["id"])

if __name__=="__main__":
    report="DemoCo FY26. S1 Revenue 200. S2 Operating profit 30. Claim: operating margin at least 10%."
    x=ask("Extract",report,{"revenue":"integer","profit":"integer"})
    y=ask("Analyze",report+str(x["output"])+" Compute margin in percentage points.",{"margin":"number"})
    z=ask("Review",report+str(y["output"])+" Is claim correct?",{"supported":"boolean"})
    print(json.dumps([x,y,z]))

