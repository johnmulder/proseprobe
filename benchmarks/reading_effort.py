"""Development probes for sentence structure, independent of length and clause count."""

from __future__ import annotations

import re
from typing import Any

from benchmarks.buried_actions import methods_lines
from proseprobe.parsers.markdown import is_example_line
from proseprobe.parsers.prose import iter_prose_sentences
from proseprobe.rules._phrases import _quoted_word_positions, iter_contiguous_matches

# These patterns recognize local word shapes, not arbitrary English syntax.
_DET = r"(?i:the|a|an|this|that|these|those|our|your|my|its|his|her|their)"
_WORD = (
    r"(?!(?:and|or|but|the|a|an|of|to|that|which|who|if|unless|while|because)\b)[a-z]+"
)
_PAST = (
    r"(?:[a-z]{2,}ed|ran|wrote|read|sent|built|saw|made|lost|bought|found|"
    r"kept|gave|chose|caught|took|brought|held|met|won|taught|led|cut|put|"
    r"grew|sold|set|heard|knew|paid|left|fell|broke|came|went|spoke|ate|said|became)"
)
_PRESENT = r"[a-z]{2,}(?<!s)(?<!u)(?<!ic)s"
_VERB = rf"(?:{_PAST}|{_PRESENT}|is|are|was|were|has|have|had|can|must|will|may|should)"
_NOUN_PHRASE = rf"{_DET}\s+{_WORD}(?:\s+(?!{_VERB}\b){_WORD})?"
_SUBJECT = rf"(?:{_NOUN_PHRASE}|[A-Z][a-z]+)"
# A subject interrupted by another subject and its verb, followed by the
# main verb. The object relative marker is often absent in short sentences.
_NESTED = re.compile(
    rf"^{_NOUN_PHRASE}\s+"
    rf"(?:(?:(?:that|which|who|whom)\s+)?{_SUBJECT}\s+){{1,2}}"
    rf"(?:{_PAST}|{_PRESENT})\s+{_VERB}\b"
)

# Require a bounded sequence after a determiner and stop at plausible
# verbs and function words. A plural ending alone is weak evidence.
_STOP = (
    rf"(?:{_DET}|{_VERB}|and|or|but|of|for|at|on|in|into|from|by|with|to|"
    r"as|if|not|when|than|then|before|after|over|under|about|through|"
    r"while|because|who|which|we|you|he|she|it|they|only|never|always|also|now)\b"
)
_MODIFIER = rf"(?!{_STOP})[a-z]+(?:-[a-z]+)?\b"
_MODIFIERS = re.compile(
    rf"\b{_DET}\s+(?:{_MODIFIER}\s+){{4,6}}{_MODIFIER}"
    rf"(?=$|[.,:;!?]|\s+{_STOP})"
)

# Only paired delimiters directly between a short subject and a likely verb.
_ASIDE = r"[\w\u2019'-]+(?:\s+[\w\u2019'-]+){6,23}"
_INTERRUPTION = re.compile(
    rf"^{_SUBJECT}\s*(?:,\s+{_ASIDE},\s+|\({_ASIDE}\)\s+|—\s*{_ASIDE}\s*—\s*){_VERB}\b"
)

# G031 counts conjunctions. Withhold that specific finding only when the
# entire sentence is an inventory of short pairs after a shopping cue.
# A free two-word item could be an instruction such as "go home".
_LABEL = r"(?:(?:red|green|black|white|brown|blue|large|small|fresh|dried)\s+)?"
# Prefer likely plurals or familiar supplies over bare imperative verbs.
_NOUN = (
    r"(?:[a-z]{3,}s|bread|flour|butter|oil|rice|fruit|salt|pepper|sugar|milk|"
    r"tea|coffee|juice|water|cream|toast|jam|bacon|soap|paper|tape|glue|chalk|ink|wax)"
)
_ITEM = rf"{_LABEL}{_NOUN}"
_PAIR = rf"{_ITEM}\s+and\s+{_ITEM}"
_PAIRS = re.compile(
    r"^(?:Buy|Bring|Pack|Get|Pick\s+up|Order|Stock|Collect|Add|Take|Shop\s+for|"
    r"(?:We|I)\s+(?:need|bought|packed)|The\s+list\s+includes|Shopping\s+list:)"
    rf"\s+(?:{_PAIR},\s+){{2,6}}{_PAIR}(?:,\s+(?:and\s+)?|\s+and\s+){_PAIR}\.?$"
)

_SIGNALS = {
    "trial.nested": (
        _NESTED,
        "Would separating these clauses make it clearer who did what?",
    ),
    "trial.modifiers": (
        _MODIFIERS,
        "Could you unpack these words to show how they fit together?",
    ),
    "trial.interruption": (
        _INTERRUPTION,
        "Could the subject and verb sit closer without losing the qualification?",
    ),
    "trial.pairs": (_PAIRS, ""),
}


def effort_questions(
    text: str, trial: str, filename: str = "draft.md"
) -> list[dict[str, Any]]:
    """Test one signal at a time on literal, source-mapped prose."""
    pattern, message = _SIGNALS[trial]
    quoted = _quoted_word_positions(text, filename)
    examples = methods_lines(text, filename, examples_only=True)
    prompts = []
    for sentence in iter_prose_sentences(text, filename):
        if (
            sentence.start_line in examples
            or sentence.context not in {"body", "list_item"}
            or is_example_line(text, filename, sentence.start_line)
        ):
            continue
        source = sentence.source_text(text)
        for match in iter_contiguous_matches(sentence, source, filename, pattern):
            line, column = sentence.source_position(match.start())
            if (line, column) in quoted:
                continue
            end_line, end_column = sentence.source_position(match.end())
            item: dict[str, Any] = {
                "rule_id": trial,
                "line": line,
                "column": column,
                "end_line": end_line,
                "end_column": end_column,
                "message": message,
                "suggestion": None,
                "evidence": source[match.start() : match.end()],
            }
            if trial == "trial.pairs":
                item.update(
                    source_rule="G031",
                    reason="short inventory pairs after a shopping cue",
                )
            prompts.append(item)
    return prompts
