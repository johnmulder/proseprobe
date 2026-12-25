# Does ProseProbe help local models write more naturally?

**December 15, 2026.** Keep the [brief-first editing guide](../../../docs/agent-integration.md#a-single-pass-with-a-local-model).
Use the scanner for a separate review. In the strongest comparison so far,
the editing prompt helped. Sending scanner notes to the model cost more
input tokens and readers preferred the version without them more often.
We still need to test whether a person using ProseProbe after the edit
makes better decisions or saves time.

## What the original test established

The [original goal](../2026-12-14-style/implementation-plan.md) was to
improve the writing while preserving facts, intent and the reader's next
action. The [fresh comparison](../2026-12-15-decision/README.md) used 24
synthetic briefs across six genres. Gemma 4 12B and GPT-OSS 20B each
wrote one draft per brief. Two blinded GPT-6 readers per model ranked
anonymous versions before seeing the source facts.

In the study, D is the draft. P is one edit using the brief and prompt. C
adds selected JSON Lines from the current scanner to the same request.
The [installed package](../2026-12-15-migration/README.md) reproduced the
trial. I checked the current source and evaluator against the frozen
candidate and used the saved responses. No new inference or human ratings
went into this assessment.

| First version against second | Wins | Ties | Losses | Missing | Net preference and 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prompt vs draft | 71 | 5 | 20 | 0 | +53.1% (+27.1% to +75.0%) |
| Current scanner plus prompt vs draft | 67 | 5 | 24 | 0 | +44.8% (+19.8% to +66.7%) |
| Current scanner plus prompt vs prompt | 6 | 72 | 16 | 2 | −10.4% (−22.9% to 0%) |
| Current scanner vs previous scanner | 0 | 92 | 2 | 2 | −2.1% (−6.25% to 0%) |

These are reader votes. The intervals resample whole briefs and apply to
these models and readers. One shared GPT-OSS edit reached the token limit.
It lost against the draft and left two votes unavailable between editing
methods. The [protocol](../2026-12-15-decision/protocol.md) required a
gain of at least ten percentage points over P and a positive lower bound.
The result does not establish a gain. Only one generated draft received
different notes from the two scanner builds, so the upgrade comparison
says little about the value of individual corrections.

## What a closer look adds

The following comparisons are exploratory. They use the same 47 completed
pairs, without the separate authored challenges. Each row of the
[case table](cases.csv) covers one brief on one model.

| Outcome | Prompt alone | With scanner notes |
| --- | ---: | ---: |
| Both readers preferred the edit to the draft | 32 | 29 |
| Of those, edits with no material error | 22 | 20 |
| Of those, edits that also preserved all required wording | 21 | 19 |
| Of those, edits that also met the requested length | 10 | 8 |

Each row adds one requirement. We have no human acceptance rates.
All 19 assisted edits that passed the first three checks passed them
with the prompt alone too. Neither method met all four conditions on
most drafts. Authorial voice and suitability for publication remain open.

**What the models saw.** In 36 pairs the editors returned identical
text because the request was shared. The other 11 drafts came from
eight briefs. Both readers preferred the assisted version on three
Gemma drafts. They preferred the prompt alone on five Gemma drafts and three
GPT-OSS drafts. On a support email, they liked seeing the transaction
label in the subject. On clock instructions, they preferred repeating
the target values where the reader needed to use them.

V001, the vocabulary rule, appeared in every request with feedback.
It supplied 17 of 21 diagnostic records. Ten of the 11 requests were
for longer passages. This comparison mostly tests vocabulary feedback
on longer writing. It cannot isolate V001's effect. Input tokens rose
from 21,478 to 23,640 across all edit requests counted per method.

**What slipped through.** Of the 47 drafts with completed edits, 27 had
at least one material error. That fell to 17 with P and 18 with C.
The prompt alone cleared all material errors on 12 drafts. With scanner
notes the model did so on 11. Both methods introduced a material error
on two previously accurate drafts.

In the case that separated P and C, the photographer had to keep time
available for two possible shots. The assisted GPT-OSS edit asked them to
commit to a shot before anyone knew whether the stool would arrive.
The prompt alone correctly asked them to keep both options open.

The scanner found 24 issues in P and 19 in C. Of 33 assisted edits with
zero findings, 13 still contained a material error. ProseProbe sees the
passage alone. It cannot infer the photographer's obligations from the
source brief. Both methods scored 22/23 on comprehension, but only five
answer pairs tested different texts.

**Where the models struggled.** On the 12 briefs asking for 150–180
words, every assisted Gemma edit fell short. Two contained a material
error. GPT-OSS met the length range on seven of its 12 assisted edits.
Ten of its 12 contained a material error. Across both models, 16 of 24 prompt-only
edits and 17 of 24 assisted edits fell short. Fifteen in each group
came in below 140 words. Shortening was common even without notes.
On the shorter briefs, 21 of 23 completed edits in each condition met
the requested 50–85 words. One seed and two model configurations cannot
predict how smaller models will behave.

## How the style goals hold up

| Goal | What the tool does well | What to test next |
| --- | --- | --- |
| Strunk and White on economy and concrete detail | Bounded phrase matching and [safer advice](../2026-12-15-decision/families.md) prevent errors such as substituting a figurative synonym for a literal word. | Test [V009 and V010](../2026-12-14-economy/README.md#which-edits-helped) together on fresh writing. In one challenge they helped preserve the distinction between deciding to merge queues and actually merging them. Protect useful repetition. |
| Pinker on the reader's perspective | The brief supplies the audience and purpose. [First-use and reference trials](../2026-12-14-flow/README.md) exposed places where a reader needs more context. | Ask readers to carry out an instruction or explain an unfamiliar term. Test one narrow change at a time. Keep uncertainty explicit. |
| Williams on actors, actions and flow | The scanner can flag concentrations of passive constructions and nominalizations. [Actor questions](../2026-12-14-actors/README.md) caught deliberately difficult cases but left all 16 generated edits unchanged. | Check who is responsible against the brief before changing the subject or verb. Let a reader judge whether a paragraph connects familiar information to the new point. |

## Priorities for the next evaluation

1. **Test the workflow people are advised to use.** Start with the same
   prompt-only edit. Give one reviewer the draft, brief and edit. Give a
   second reviewer the same materials plus scanner findings. Rotate assignments
   across briefs. Have independent readers compare the final texts blind.
   Track useful corrections found only with the tool, harmful changes,
   author acceptance, voice preservation and minutes spent.
2. **Check the brief before accepting a rewrite.** In the offline study,
   test a checklist for names, exact wording, numbers and units, word range
   and required actions. Flag differences for review. Check agency, scope,
   uncertainty and missing facts against the source. Allow the writer to
   retain the draft or fix one sentence. Measure whether this prevents
   mistakes without adding filler or discarding good edits.
3. **Test narrower help on smaller models.** Start with targeted economy
   advice and a separate trial of [stacked modifiers](../2026-12-14-flow/README.md#which-edits-sounded-more-natural).
   Compare a single passage-specific suggestion with no suggestion.
   Keep the five profiles unchanged while testing. Include at least one
   3–8B model, several seeds and genuinely longer work. Report each model
   separately. Use the [planned 60 fresh briefs](../2026-12-14-style/local-model-study.md#2-build-fresh-separated-samples)
   and independent people for confirmation only after development.

## Reading the case table

I joined the [public votes and settled factual judgments](../2026-12-15-decision/results.json)
to the saved draft and edit scans by case ID. I verified the evidence hashes
and rebuilt the notes from the saved scans. The CSV omits private text.
Each comparison has two reader outcomes in slot order. W means the first
version won, L means it lost, T means tie and ? means unavailable. The
failed T01 request has blank edit measures. Blank answer fields indicate
no scored question. A 1 in an error or missing-wording column indicates
a problem. A 1 in an answer column means correct.

Word counts use whitespace-separated tokens across the returned text,
including any subject line. Counting words with a pattern that keeps
internal apostrophes and hyphens together gave the same number of
below-range longer edits in both methods. The findings columns use
the current scanner for all three versions. Repeated rule IDs indicate
separate diagnostic records in the request.
