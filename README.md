# Grounded or Not

A small, deterministic checker that compares each claim in an AI-generated support answer with a reference policy document.

## Requirements

- Python 3.10+
- No third-party packages and no paid API

## Run the examples

From the project root:

```bash
python -m unittest discover -s tests -v
python -m grounded_checker --reference examples/policy.txt --answer examples/answer_supported.txt
python -m grounded_checker --reference examples/policy.txt --answer examples/answer_unsupported.txt
python -m grounded_checker --reference examples/policy.txt --answer examples/answer_partial.txt
```

You can also pass required facts that should appear in the answer:

```bash
python -m grounded_checker \
  --reference examples/policy.txt \
  --answer examples/answer_supported.txt \
  --required-fact "Digital gift cards are non-refundable."
```

## Verdicts

- `SUPPORTED`: strong meaningful-term coverage from a reference sentence.
- `PARTIALLY_SUPPORTED`: some overlap, but incomplete coverage or unsupported numeric detail.
- `NOT_SUPPORTED`: no sufficiently similar reference sentence.
- `CONTRADICTED`: a likely polarity mismatch in a closely matching sentence.

The JSON output includes the claim, verdict, evidence sentence(s), explanation, and a rough overlap score.

## Design

1. Split the answer into sentence-like claims.
2. Normalize words and remove common stopwords.
3. Compare each claim with reference sentences using directional token coverage.
4. Check numeric details and a simple negation signal.
5. Return JSON with evidence and explanations.
6. Optionally compare required facts with the answer to identify omissions.

The checker intentionally avoids an LLM so that it is free, reproducible, and easy to inspect.

## Limitations

This is a transparent baseline, not a semantic fact-checker. It can miss paraphrases (for example, "money back" versus "refund"), mistake shared keywords for support, and mishandle complex negation, exceptions, pronouns, dates, and reasoning across multiple sentences. Its scores are heuristic, not calibrated confidence. Human review is needed before using the result for customer-facing decisions.

## What I would change with more time

I would add a stronger claim extractor and a semantic entailment layer, then evaluate both against a labelled set of policy/answer pairs. I would also add adversarial tests for paraphrases, negation, exceptions, and conflicting policy revisions.

## Scope

Built as a take-home exercise using deterministic checks. No external API, credentials, private data, or employer material is required.
