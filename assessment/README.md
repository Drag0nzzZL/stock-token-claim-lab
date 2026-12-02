# Institutional claim assessment

Run these commands from the repository's `code/` directory. Python 3.9 or newer is sufficient. When the repository root is the code bundle itself, run them from that root.

```sh
python -B assessment/assess.py
python -B assessment/assess.py assessment/note_h_input.json
python -B -m unittest discover -s assessment -v
```

The first two commands print the same JSON record to standard output. An explicit input filename lets the reviewer supply another coded case. The program resolves its bundled schema and default input beside the script. This off-chain Python module runs directly and needs no compilation, blockchain deployment, credentials or paid data service.

## Input and decision rules

The input is a human analyst's coding of one enforceable instrument, with contract excerpts and field-level references. The program does not parse legal documents, verify the method used to obtain the source text, or estimate the chance of an intermediary failing. The supplied Note H is fictional.

* `metadata` holds the instrument identifier, parties, recourse, custody, settlement, governing laws and date. Supply the terms as documented for the investor under review.
* `holder_facts` records four independent legal tests defined in `CLAIMS`. Use JSON `true` or `false` for documented findings and `null` for a material unknown. A single true test and three false tests establish the primary class for this prototype. Multiple positive tests, no positive test, any unknown test or a missing primary-claim evidence reference yields `unresolved`. A reviewer can then split distinct contract legs and assess each separately. Custody and the settlement formula remain separate fields.
* `rubric_terms` records the applicable anchors for each dimension in `ANCHORS`. Set `status` to `confirmed`, `missing` or `conflicting`. Compatible provisions can coexist. An on-demand facility subject to an issuer suspension clause receives the higher applicable grade, 3. Source disagreement about the existence of that power gives a null score. A documented conflict of laws can itself establish a jurisdiction grade of 3. Insufficient evidence to decide which jurisdiction anchor fits yields null.
* `evidence` contains short references, the corresponding terms and JSON Pointers to the supported fields. An axis without a supporting pointer or a confirmed anchor gets a null score. The validity of a pointer establishes its target field, not the underlying legal interpretation.
* A 3 in any dimension, a null score or an unresolved class triggers `escalate`. Otherwise the result is `standard_review`. Both are review routes. The scores are ordinal and no average is calculated.

## Reproducing the example

In H.1 the institution holds an unsecured note. The issuer owns the hedge shares at a custodian. H.2 permits suspension of cash redemption, H.3 sets a dividend formula, H.4 identifies a cross-border claims route and H.5 limits transfers to approved wallets. The expected output is `linked_security`, with grades 3, 2, 3, 2 and 2 for redemption, dividend, intermediary failure, jurisdiction and transfer respectively. The review outcome is `escalate`.

`claim_schema.json` is the final presentation's Draft 2020-12 schema, including the original complete worked example. A regression test compares the generated record to that embedded example. The tests also cover all four class outcomes, all 15 dimension-specific anchors and isolated negative cases. Test inputs used to isolate a policy rule need not represent coherent marketed products.
