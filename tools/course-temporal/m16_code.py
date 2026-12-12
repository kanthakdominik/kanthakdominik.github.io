import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PLAIN = """
$ temporal workflow show -w order-5001 -o json      # input of event 1, base64 decoded
{'encoding': 'json/plain'}
{"orderId":"5001","customer":"acme","total":120.5,"cardNumber":"4111111111111111"}
"""

SA_CREATE = """
$ temporal operator search-attribute create --name CustomerId --type Keyword --name OrderStatus --type Keyword
Search attributes have been added
$ temporal operator search-attribute create --name OrderTotal --type Double
Search attributes have been added
"""

SA_CODE = """
public static final SearchAttributeKey<String> CUSTOMER = SearchAttributeKey.forKeyword("CustomerId");
public static final SearchAttributeKey<String> STATUS   = SearchAttributeKey.forKeyword("OrderStatus");
public static final SearchAttributeKey<Double> TOTAL    = SearchAttributeKey.forDouble("OrderTotal");

// client: set at start
WorkflowOptions.newBuilder()
        .setTaskQueue("data").setWorkflowId("order-" + id)
        .setTypedSearchAttributes(SearchAttributes.newBuilder()
                .set(CUSTOMER, customer).set(TOTAL, total).set(STATUS, "NEW").build())
        .setMemo(Map.of("note", "gift wrap, deliver after 17:00"))
        .build();

// workflow: change as it goes
public String process(Order o) {
    Workflow.upsertTypedSearchAttributes(STATUS.valueSet("PAYING"));
    String p = payments.charge(o);
    Workflow.upsertTypedSearchAttributes(STATUS.valueSet("SHIPPING"));
    Workflow.upsertMemo(Map.of("payment", p));
    Workflow.sleep(Duration.ofSeconds(20));
    Workflow.upsertTypedSearchAttributes(STATUS.valueSet("DONE"));
    return "done " + o.orderId() + " " + p;
}
"""

QUERIES = """
$ temporal workflow list --query "CustomerId='acme'"
  Running  order-5002  OrderWf  11 seconds ago
  Running  order-5001  OrderWf  14 seconds ago

$ temporal workflow list --query "OrderTotal > 1000 AND ExecutionStatus='Running'"
  Running  order-5004  OrderWf  4 seconds ago
  Running  order-5002  OrderWf  11 seconds ago

$ temporal workflow list --query "OrderStatus='SHIPPING'"
  Running  order-5004 ... order-5001  (all four)

$ temporal workflow count --query "WorkflowType='OrderWf' GROUP BY ExecutionStatus"
Total: 9
Group total: 3, values: Running
Group total: 6, values: Completed

$ temporal workflow count --query "CustomerId IS NOT NULL GROUP BY OrderStatus"
Error: invalid query: operation is not supported: 'GROUP BY' clause is not supported for search attribute OrderStatus

$ temporal workflow list --query "note='gift'"
Error: failed listing workflows: invalid query: invalid search attribute: note
"""

DESCRIBE = """
$ temporal workflow describe -w order-5002
  Memo              map[note: ... "gift wrap, deliver after 17:00"  payment: ... "pay-5002 card ****1111"]
  SearchAttributes  map[CustomerId: ... "acme"  OrderStatus: ... "SHIPPING"  OrderTotal: ... 2400.0  BuildIds: ...]
"""

CODEC = """
public class CryptCodec implements PayloadCodec {
    static final String ENC = "binary/encrypted";
    private final SecretKeySpec key;                       // from a secret store, not from code
    private final SecureRandom random = new SecureRandom();

    @Override public List<Payload> encode(List<Payload> in) {
        List<Payload> out = new ArrayList<>();
        for (Payload p : in) {
            byte[] iv = new byte[12]; random.nextBytes(iv);
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(128, iv));
            byte[] enc = c.doFinal(p.toByteArray());           // whole payload, metadata included
            out.add(Payload.newBuilder()
                    .putMetadata("encoding", ByteString.copyFromUtf8(ENC))
                    .putMetadata("encryption-key-id", ByteString.copyFromUtf8("key-2026-12"))
                    .setData(ByteString.copyFrom(iv).concat(ByteString.copyFrom(enc)))
                    .build());
        }
        return out;
    }

    @Override public List<Payload> decode(List<Payload> in) {
        // payloads with another encoding pass through unchanged;
        // for ours: split IV, decrypt, Payload.parseFrom(...)
    }
}

DataConverter converter = new CodecDataConverter(
        DefaultDataConverter.newDefaultInstance(), List.of(new CryptCodec(secret)));
WorkflowClient client = WorkflowClient.newInstance(service,
        WorkflowClientOptions.newBuilder().setDataConverter(converter).build());
// the worker factory takes its converter from this client
"""

ENC_OUT = """
$ temporal workflow show -w order-5005 -o json      # input of event 1
{'encoding': 'binary/encrypted', 'encryption-key-id': 'key-2026-12'} sCkU9DN0lmJMTUOylhXgLrQpmVkKS7MJdnvBg8JYDa4ybyXq...

$ temporal workflow show -w order-5005
  Result          {"metadata":{"encoding":"YmluYXJ5L2VuY3J5cHRlZA==",...},"data":"N/JKzUaojoKMGN595+n7zD1k..."}
  ResultEncoding  binary/encrypted

$ temporal workflow describe -w order-5005
  Memo   map[note:metadata:{key:"encoding" value:"binary/encrypted"} ... data:"I:t\\x8bZ\\"..."]
  SearchAttributes  map[CustomerId: ... "acme"  OrderStatus: ... "DONE"  OrderTotal: ... 300.0]
"""

WRONG = """
order-5006: encrypted client, worker without the codec
    4  WorkflowTaskFailed   WORKFLOW_TASK_FAILED_CAUSE_WORKFLOW_WORKER_UNHANDLED_FAILURE
       - Failure handling event 3 of type 'EVENT_TYPE_WORKFLOW_TASK_STARTED' during execution.
       - No PayloadConverter is registered for an encoding: binary/encrypted
"""

SERVER = """
HttpServer s = HttpServer.create(new InetSocketAddress(8888), 0);
for (String op : List.of("encode", "decode")) {
    s.createContext("/" + op, ex -> {
        ex.getResponseHeaders().add("Access-Control-Allow-Origin", "http://localhost:8233");  // Web UI
        ex.getResponseHeaders().add("Access-Control-Allow-Headers", "Content-Type,X-Namespace,Authorization");
        if (ex.getRequestMethod().equals("OPTIONS")) { ex.sendResponseHeaders(200, -1); return; }
        Payloads.Builder in = Payloads.newBuilder();
        JsonFormat.parser().merge(new String(ex.getRequestBody().readAllBytes(), UTF_8), in);
        List<Payload> res = op.equals("encode") ? codec.encode(in.getPayloadsList())
                                                : codec.decode(in.getPayloadsList());
        byte[] out = JsonFormat.printer().print(Payloads.newBuilder().addAllPayloads(res).build())
                .getBytes(UTF_8);
        ex.getResponseHeaders().add("Content-Type", "application/json");
        ex.sendResponseHeaders(200, out.length);
        ex.getResponseBody().write(out);
        ex.close();
    });
}
s.start();
"""

SERVER_OUT = """
$ temporal workflow show -w order-5005 --codec-endpoint http://localhost:8888
  Status          COMPLETED
  Result          "done 5005 pay-5005 card ****1111"
  ResultEncoding  json/plain

$ temporal workflow describe -w order-5005 --codec-endpoint http://localhost:8888
  Memo   map[note: ... "gift wrap, deliver after 17:00"  payment: ... "pay-5005 card ****1111"]

codec server log:
decode 1 payload(s) for namespace default
decode 1 payload(s) for namespace default
...
"""
