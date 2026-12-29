"""Check short common prompts, transport fidelity and five-way eligibility before local generation."""

from trial import answer_prompts as prompts
from trial.framework_compare import ARMS, body, payload
from trial.integer_policy import envelope
from trial.local_cpu import STRONG, STRONG_SHA


def job(arm, d=38):
    return dict(domain=d, arm=arm, question="Count every visible event.", skip=None)


def test_same_release_question_and_task_for_every_path():
    for d in (38, 39, 40):
        for arm in ARMS:
            j = job(arm, d)
            if arm == "native":
                request = prompts.own(j)
            elif arm in {"haystack", "pydantic_ai"}:
                request = body(j, profile=prompts)
            else:
                p = prompts.peer(j)
                request = dict(messages=[dict(role="user", content=p["context"] + " " + p["question"])])
            prompts.validate(j, request)
    assert STRONG.endswith(".gguf") and len(STRONG_SHA) == 64


def test_only_one_complete_known_fence_can_be_removed():
    for arm in ARMS:
        tag, raw = (
            ("json", '{"answerable":false,"sql":null,"missing":["color"]}')
            if arm == "native"
            else ("sql", "SELECT 1")
        )
        text = f"```{tag}\n{raw}\n```"
        reply = payload(text)
        assert envelope(prompts.transport(reply, arm))[0] == raw
        assert envelope(reply)[0] == text
        for bad in (
            text + " more",
            "text " + text,
            text + "\n" + text,
            text[:-1],
            "```python\n" + raw + "\n```",
        ):
            assert envelope(prompts.transport(payload(bad), arm))[0] == bad
        reply["choices"][0]["finish_reason"] = "length"
        assert envelope(prompts.transport(reply, arm))[0] is None
