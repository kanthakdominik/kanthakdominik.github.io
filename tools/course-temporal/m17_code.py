import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>org.springframework.ai</groupId><artifactId>spring-ai-bom</artifactId>
      <version>2.0.1</version><type>pom</type><scope>import</scope>
    </dependency>
  </dependencies>
</dependencyManagement>

<dependency>
  <groupId>io.temporal</groupId><artifactId>temporal-spring-boot-starter</artifactId><version>1.42.0</version>
</dependency>
<dependency>
  <groupId>io.temporal</groupId><artifactId>spring-ai</artifactId><version>0.1.1</version>   <!-- public preview -->
</dependency>
<dependency>
  <!-- in a real project: a model starter, e.g. spring-ai-starter-model-openai -->
  <groupId>org.springframework.ai</groupId><artifactId>spring-ai-client-chat</artifactId>
</dependency>
"""

WF = """
@WorkflowImpl(workers = "agent-worker")
public class SupportAgentImpl implements SupportAgent {
    private String decision;

    /** A plain tool: runs on the workflow thread, so it may wait durably. */
    public class ManagerTool {
        @Tool(description = "Ask a manager to approve a refund above 100 EUR")
        public String askManager(String orderId, double amount) {
            boolean answered = Workflow.await(Duration.ofHours(24), () -> decision != null);
            return answered ? decision : "no answer within 24 h";
        }
    }

    @Override
    public String handle(String question) {
        SupportTools tools = Workflow.newActivityStub(SupportTools.class,         // tools = activities
                ActivityOptions.newBuilder().setStartToCloseTimeout(Duration.ofSeconds(30)).build());
        ChatClient chat = TemporalChatClient.builder(ActivityChatModel.forDefault())  // model = activity
                .defaultSystem("You are a support agent for an online shop. Use the tools.")
                .defaultTools(tools, new ManagerTool())
                .build();
        return chat.prompt().user(question).call().content();                    // the whole agent loop
    }

    @Override public void decide(String d) { decision = d; }                       // signal from a manager
}
"""

TOOLS = """
@ActivityInterface
public interface SupportTools {
    @Tool(description = "Look up an order: status, amount, delivery")
    String checkOrder(String orderId);

    @Tool(description = "Refund an amount for an order")
    String refund(String orderId, double amount);
}

@Component
@ActivityImpl(workers = "agent-worker")
public class SupportToolsImpl implements SupportTools {
    public String checkOrder(String orderId) { return "order " + orderId + ": delivered damaged, paid 180.00 EUR"; }
    public String refund(String orderId, double amount) { return "refund R-" + orderId + " of " + amount + " EUR issued"; }
}
"""

MODEL = """
/** Stands in for a real LLM: decides the next step from the conversation so far. */
@Component
public class ScriptedModel implements ChatModel {
    @Override
    public ChatResponse call(Prompt prompt) {
        // collect tool results already present in the conversation
        // no checkOrder yet       -> ask for tool checkOrder(7001)
        // no askManager yet       -> ask for tool askManager(7001, 180.0)
        // approved, no refund yet -> ask for tool refund(7001, 180.0)
        // otherwise               -> final answer with the refund result
    }
}
"""

RUN1 = """
MODEL CALL 1: 2 messages, tool results so far []
TOOL checkOrder 7001 attempt 1
MODEL CALL 2: 4 messages, tool results so far [checkOrder]
INFO agent.SupportAgentImpl : waiting for manager: 180.0
"""

HIST = """
$ temporal workflow show -w support-7001        # activity events only, with type and input size
    5  ActivityTaskScheduled   CallChatModel   startToClose 120s  maxAttempts 3   input 1759 B
   11  ActivityTaskScheduled   CheckOrder      startToClose 30s                   input    6 B
   17  ActivityTaskScheduled   CallChatModel                                      input 2092 B
   23  TimerStarted                                       <- askManager: Workflow.await(24 h)
   24  WorkflowExecutionSignaled                          <- decide("approved by anna")
   28  TimerCanceled
   29  ActivityTaskScheduled   CallChatModel                                      input 2412 B
   35  ActivityTaskScheduled   Refund                                             input    6 B
   41  ActivityTaskScheduled   CallChatModel                                      input 2733 B
   47  WorkflowExecutionCompleted  "Refund for order 7001: \\"refund R-7001 of 180.0 EUR issued\\""
"""

RESULT5 = """
result of event 5 (CallChatModel):
{"generations":[{"message":{"content":"","role":"assistant",
  "tool_calls":[{"id":"call-checkOrder","type":"function",
                 "function":{"name":"checkOrder","arguments":"{\\"orderId\\":\\"7001\\"}"}}], ...}}],
 "metadata":{"model":"", ..., "usage":{"prompt_tokens":0,"completion_tokens":0,"total_tokens":0}}}
"""

CRASH = """
# worker killed while the agent waits for the manager, then started again
$ temporal workflow signal -w support-7001 --name decide --input '"approved by anna"'
Signal workflow succeeded

new worker process:
MODEL CALL 1: 6 messages, tool results so far [checkOrder, askManager]
TOOL refund 7001 180.0
MODEL CALL 2: 8 messages, tool results so far [checkOrder, askManager, refund]
"""

RETRIES = """
spring.ai.openai.chat.max-retries=0     # let Temporal retry, not the provider SDK as well
"""
