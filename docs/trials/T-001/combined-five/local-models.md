# Local model candidates

The comparison stays on [Qwen3 4B Instruct 2507](../end-to-end-five/protocol.md).
No proposal below changes a registered study. For each new model, first
verify the artifact and compatibility, run a small separate calibration,
then freeze it before any independently scored test. Use the same model
and budget across systems. Retain all errors. No hosted calls.

| Candidate | Evidence and limit | Decision for this machine |
|---|---|---|
| [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | The publisher documents direct responses through API settings. The default may use reasoning tokens. The [pinned Q4_K_M text weights](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/blob/9f870da1e1c96da710c13926d36c6946bb7ebb38/Qwen3.5-9B-Q4_K_M.gguf) take 5.68 GB before runtime overhead. | Best candidate here for a separate, single-slot CPU check across both operation selection and direct drafting. Verify actual output shape, memory and latency first. |
| [Qwen3-Coder-30B-A3B](https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct) | A sparse coding model with 3.3 billion parameters active per token. Its [Q4_K_M file](https://huggingface.co/ggml-org/Qwen3-Coder-30B-A3B-Instruct-GGUF/blob/main/Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf) is 18 GB. | Defer. The file alone exceeds the available physical memory observed during this run. |
| [Arctic-Text2SQL-R1-7B](https://huggingface.co/Snowflake/Arctic-Text2SQL-R1-7B) | Snowflake reports 68.5% execution accuracy on BIRD test and 15.6% on Spider2.0-DK. The model targets SQL. | Consider as a separate SQL-only baseline. Its published results cannot estimate our rate of correct operations, named refusals or DAX answers. |

On 21 December 2026 at 15:37 Paris time the PC reported about 7 GiB of
available physical memory, six physical CPU cores and an approximately
4 GiB discrete GPU while other work was running. Availability varies.
A file size cannot establish that a model fits or runs well. Keep one
model active at a time and leave the main comparison unchanged.

The selected download is a local trial artifact under Apache 2.0.
Its expected SHA-256 is
`03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`.
Keep the model files outside the repository. No vendor number above
establishes a winner on Ontaix.
