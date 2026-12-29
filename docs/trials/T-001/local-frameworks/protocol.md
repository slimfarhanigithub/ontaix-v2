# Small local language-model development trial

21 December 2026 in Paris. Freeze before receiving new questions.
This tests genuine independent model choices with no paid calls. It
does not qualify a production deployment or replace a prior score.

Use the five tested paths in the [adapter registration](../five-frameworks/protocol.md).
Freeze their weekly guide, templates, permissions, one-shot parser
and derived compiler. No feedback, SQL correction by hand or retries.
An independent author supplies nine fresh questions on the three
familiar releases, two answerable and one unavailable on each.
Use one aggregate and one grouped or conditional calculation per
domain. Repeat the second answerable case per domain. Rotate path
order. Reject prior exact questions and repeat the same prompt
for the repeat. Preserve all first outcomes and errors. The model
gets the authorized schema and instructions only. No expected values,
data rows, examples taken from these questions or external tools.

Use the [publisher model](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF)
Q4_K_M under Apache-2.0 at f86cb2c1fa58255f8052cc32aeede1b7482d4361,
SHA-256 `cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046`.
Use the [MIT CPU runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b13565)
Windows x64, archive SHA-256 `b04710b727a01a358d53fe5acc00db001967b2bc3db7b7821a4fac5e297c39ef`.
Local CPU only, one worker, four threads, context 8,192, greedy
sampling, seed 42, 512 new tokens per call, no conversation history
or prompt caching. No format enforcement specific to any path.
Use the same model for all five. Each independent request gets
the framework's own messages. Haystack and Pydantic AI share the
same custom prompt so identical model answers are possible.

Score out of nine unique questions per path. A numerical answer must
match both independent references on every one of the six authorized
integer populations, including empty inputs. Require one exact
integer. An unavailable field needs an explicit correct reason,
without an attempted answer. Report every veto, false refusal,
wrong number, false acceptance, incomplete response, instability,
latency and token count. No SQL may run unless approved by the
common scope and syntax checks on the isolated synthetic test stack.
Count disagreements and timeouts as misses. Keep repeated questions
separate. No inference about market leadership, production latency
or performance on new schemas from this small development run.
