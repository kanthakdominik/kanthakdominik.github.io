import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm16_code.py'))
code = C['code']

M = dict(
n=16, t="Data: encryption, search attributes, memo", short="Data", track="Advanced",
intro="Everything you pass to workflows and activities ends up in the history on the server, in a database that your team often does not control, and in Temporal Cloud not even your company does. This module shows how data goes through the converter and the codec, how to encrypt it so the server sees only ciphertext, how to still read it in the CLI through a codec server, and how to find executions by business data with search attributes and memo. All results come from server 1.32.3.",
lessons=[
("How data gets into the history", r"""
<p>Every argument, result, signal or update goes through two stages in the SDK before it leaves the process. First the data converter turns a Java object into a <em>payload</em>: bytes with metadata, the most important of which is the encoding name. By default a record becomes JSON with the <code>json/plain</code> encoding. Then an optional codec transforms the finished payloads: compresses them, encrypts them, or does anything else that can be reversed. On the way back the same happens in reverse order.</p>
<p>Without a codec the server stores data readable by anyone with access to the database, the CLI or the Web UI. An order with a card number in its argument looks like this in the history:</p>
""" + code('text', C['PLAIN']) + r"""
<table>
<thead><tr><th>What</th><th>Goes through the codec</th></tr></thead>
<tbody>
<tr><td>Arguments and results of workflows, activities, Nexus operations</td><td>Yes</td></tr>
<tr><td>Signals, queries, updates, heartbeat details</td><td>Yes</td></tr>
<tr><td>Memo</td><td>Yes</td></tr>
<tr><td>Error messages and stack traces</td><td>Only with <code>encodeFailureAttributes</code> enabled in <code>CodecDataConverter</code></td></tr>
<tr><td>Search attributes</td><td>No; the server must read them to search by them</td></tr>
<tr><td>Ids, workflow and activity types, task queue names</td><td>No</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Process variables in the engine database</b></div><p>In Camunda, process variables sit in the engine database in readable form and are visible in Cockpit or Operate. Encryption is up to you, usually by keeping only ids in variables and sensitive data in a separate system. In Temporal the same rule is still good, but the codec offers a second option: data can pass through the server and the server still cannot read it.</p></aside>
"""),
("Encryption with a codec", r"""
<p>A codec is an implementation of the <code>PayloadCodec</code> interface with two methods, <code>encode</code> and <code>decode</code>. Ours encrypts the whole payload, metadata included, with AES-GCM and adds a key id so that keys can be rotated later:</p>
""" + code('java', C['CODEC']) + r"""
<p>The converter with the codec is set on the client. A worker inherits it from the client its worker factory was built from, so the client that starts workflows and every worker must have the same codec and access to the same keys. After starting order 5005 with encryption, the server sees only ciphertext:</p>
""" + code('text', C['ENC_OUT']) + r"""
<p>Arguments, result and memo are unreadable. Search attributes stayed in the clear, because the server has to index them. That is an important limitation: sensitive data must never go into search attributes, even when everything else is encrypted.</p>
<p>What happens when one of the workers has no codec? We started an encrypted order while only a worker without encryption was running:</p>
""" + code('text', C['WRONG']) + r"""
<p>The worker could not turn a payload with the <code>binary/encrypted</code> encoding into an object, so the workflow task failed. The workflow did not go into a failed state; it waited and retried the task, exactly like a bug in workflow code in module 10. Once a worker with the codec is deployed, the execution would move on.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Deploy the codec before the data</b></div><p>When introducing encryption into a running system, first deploy everywhere a codec that can read both formats, and only then switch on encryption for new data. The <code>decode</code> method in the example passes payloads with another encoding through unchanged precisely so that old, unencrypted histories keep replaying.</p></aside>
"""),
("The codec server", r"""
<p>Encryption has a cost: the CLI and Web UI show ciphertext, so nobody can see what data a workflow is stuck with. The solution is a codec server, a small HTTP service with two endpoints, <code>/encode</code> and <code>/decode</code>, that accept and return payloads as JSON. The CLI and Web UI send it data to decrypt, and the key never reaches the Temporal server:</p>
""" + code('java', C['SERVER']) + r"""
<p>The same codec object the workers use now decrypts data for people. The CLI gets the codec server address with the <code>--codec-endpoint</code> option, and the Web UI in its settings in the browser:</p>
""" + code('text', C['SERVER_OUT']) + r"""
<ol>
<li>Requests to the codec server are sent by the user's browser or CLI, not by the Temporal server. That is why the codec server can live in a company network that Temporal Cloud cannot reach.</li>
<li>The Web UI calls it from the browser, so the server must answer with CORS headers for the Web UI address, as in the example.</li>
<li>A codec server decrypts data for anyone who can call it. In production it must check the user's identity, for example a token the Web UI passes in the <code>Authorization</code> header, and the namespace from the <code>X-Namespace</code> header.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Compress before encrypting</b></div><p>The SDK ships a ready <code>ZlibPayloadCodec</code>. Ciphertext does not compress, so if you want both, the codec list in <code>CodecDataConverter</code> must start with compression. Remember also that encryption does not lift the size limits from module 9; it even makes payloads slightly larger.</p></aside>
"""),
("Search attributes", r"""
<p>The workflow list in the CLI and Web UI can filter by system fields: type, status, start time. To search by business data, such as the customer or the amount, you need custom search attributes. First they are registered in the namespace, with a type:</p>
""" + code('text', C['SA_CREATE']) + r"""
<p>The types are <code>Keyword</code> for exact matches, <code>Text</code> for full-text search, <code>Int</code>, <code>Double</code>, <code>Bool</code>, <code>Datetime</code> and <code>KeywordList</code>. The client sets values at start, and the workflow can change them while it runs:</p>
""" + code('java', C['SA_CODE']) + r"""
<p>The workflow updates <code>OrderStatus</code> at every step, so the workflow list becomes an order status board. We started four orders for three customers:</p>
""" + code('text', C['QUERIES']) + r"""
<ol>
<li>Queries combine custom and system attributes with <code>AND</code>, <code>OR</code>, comparisons, <code>IN</code>, <code>BETWEEN</code> and <code>IS NULL</code>.</li>
<li><code>GROUP BY</code> worked only for <code>ExecutionStatus</code>. The server rejected grouping by a custom attribute.</li>
<li>A name that is not a registered attribute ends with <code>invalid search attribute</code>, even when it is a memo key.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Attributes are an index, not storage</b></div><p>Every attribute change is an <code>UpsertWorkflowSearchAttributes</code> event in the history and a write to the visibility store. The index is updated with a small delay, so the list may briefly show the previous state. Do not use the workflow list as a source of truth in business logic; read the state your code needs with a query to the specific workflow.</p></aside>
"""),
("Memo and choosing where data goes", r"""
<p>A memo is a map of extra information attached to an execution. Unlike search attributes it is not indexed, needs no registration, goes through the codec and may hold any object. It shows up in the workflow description and in the Web UI:</p>
""" + code('text', C['DESCRIBE']) + r"""
<table>
<thead><tr><th>Place</th><th>Searchable</th><th>Encrypted by codec</th><th>For what</th></tr></thead>
<tbody>
<tr><td>Arguments and results</td><td>No</td><td>Yes</td><td>Data the workflow code needs</td></tr>
<tr><td>Search attributes</td><td>Yes</td><td>No</td><td>A few fields to filter the list by: customer, status, amount, region</td></tr>
<tr><td>Memo</td><td>No</td><td>Yes</td><td>A description for people: a note, a ticket link, a summary</td></tr>
<tr><td>External store with an id in the history</td><td>In that store</td><td>Per the store</td><td>Large files, personal data that must be deletable</td></tr>
</tbody>
</table>
<p>The last row needs a comment. The history is immutable, so personal data written into it cannot be deleted on a customer's request other than by deleting the whole execution after the retention period. If the law requires data to be deletable, keep it outside Temporal and pass only an id. Codec encryption helps only indirectly: deleting the key makes the data unreadable, but then all data encrypted with that key becomes unreadable too.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Few attributes, well chosen</b></div><p>The number of custom attributes in a namespace is limited, and every upsert is a history event. Pick a few fields that people will really search by during an incident or in daily operations, and agree on them for the whole namespace, because attributes are shared by all workflow types.</p></aside>
"""),
],
quiz=[
("What does the server see in the history by default?", ["Ciphertext", "JSON with the json/plain encoding, readable by anyone with access", "Only ids", "Nothing"], 1, "Without a codec the card number was in the history in the clear."),
("What does the codec not encrypt?", ["Arguments", "Memo", "Search attributes", "Result"], 2, "The server must read them to search by them."),
("What happened when a worker without the codec got an encrypted workflow?", ["The workflow failed", "The workflow task failed (No PayloadConverter for binary/encrypted) and was retried", "The worker decrypted the data", "The server rejected the start"], 1, "Once a worker with the codec is deployed, the execution moves on."),
("Who sends data to the codec server?", ["The Temporal server", "The user's CLI or browser", "The worker", "The database"], 1, "The key never reaches the Temporal server."),
("In which order should compression and encryption be combined?", ["Encryption first", "Compression first", "Either", "They cannot be combined"], 1, "Ciphertext does not compress."),
("What did the server allow grouping by in count?", ["Any attribute", "Only ExecutionStatus", "Memo", "Nothing"], 1, "GROUP BY OrderStatus was rejected."),
("Where should a note for support that nobody will search by go?", ["A search attribute", "The memo", "The workflow name", "The task queue name"], 1, "The memo is not indexed and goes through the codec."),
("How should personal data that must be deletable be handled?", ["Put it in attributes", "Keep it outside Temporal and pass an id", "Put it in the memo", "Nothing can be done"], 1, "The history is immutable."),
],
)
