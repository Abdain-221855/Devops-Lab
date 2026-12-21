# Research decision log

Written 2026-12-21, **before** the experiments in `reports/run_experiments.py` were run.
Result files from earlier work already existed in the repository (`docs/FINDINGS.md`,
`frontend/src/assets/data/analysis.json`: a single 80/20 holdout, the official train/test split, and a
two-fold travel-purpose generalisation test). The rule below was therefore set after earlier results
existed and must not be described as pre-registered.

| # | Decision | Alternatives considered | Reason |
|---|----------|-------------------------|--------|
| D1 | Task: binary classification, positive class `satisfied`; primary metric accuracy, secondary macro-F1 and ROC-AUC | Balanced accuracy only | The baseline paper reports accuracy only, so accuracy is needed for comparison; the target is 43.3 / 56.7 percent, so accuracy is not degenerate. F1 and AUC added for robustness. |
| D2 | Working sample: all 129,880 pooled records (Kaggle train 103,904 + test 25,976) | Train file only; random subsample | The baseline paper analysed 129,880 cases, so pooling matches it. The full source is small (about 12 MB), every model trains in seconds, so no subsampling is needed; sample size is justified with a learning curve (Stage 2 file). |
| D3 | Splits: 10 repeated stratified random 80/20 hold-outs, seeds 0 to 9, identical for every model | Time-ordered or grouped splits; k-fold | Rows are independent survey respondents (`id` unique, no repeated entity, no time field), so random stratified splits are valid. 10 repeats give a spread estimate. The official Kaggle partition is evaluated additionally as one fixed split. |
| D4 | Baseline-paper protocol (fit and score on all 129,880 rows, in-sample) reproduced separately as `resubstitution` | Only held-out | The baseline's Table 13 sums to 129,880 cases with no split, so its 87.5 percent is an in-sample figure. Reporting both lets the difference be seen. |
| D5 | Missing `Arrival Delay in Minutes` (310 train + test rows) imputed with the training-fold mean inside each pipeline (resubstitution protocol: mean of all rows, as in the baseline) | Drop rows; median | Mean imputation matches the baseline; fitting the imputer on the training fold prevents leakage. |
| D6 | Models: majority class (M0); one-feature rule on `Type of Travel` (M1); logistic regression on the 22 predictors without TOTAL (M2, the deployed model); logistic regression with TOTAL added (M3, the baseline paper's covariate set); PCA(10) + logistic regression (M4, analogue of the baseline's 10-factor model); histogram gradient boosting (M5) | Random forest, SVM, neural network | M0 and M1 give reference points. M2 is what the system serves. M3 and M4 are the baseline paper's two models. M5 is one standard strong nonlinear method for tabular data, included to show how much of the error is due to the linear form. No other model is added. |
| D7 | `TOTAL` excluded from the primary model | Include as the baseline does | TOTAL is the sum of 14 other predictors (exactly collinear) and adds no information; including it is evaluated as M3. |
| D8 | PCA is used instead of the baseline's rotated common-factor analysis | scikit-learn FactorAnalysis | A 10-factor `FactorAnalysis` fit did not converge in earlier tests (`docs/FINDINGS.md`); PCA is a stated substitute, not a replication. |
| D9 | Regularisation: scikit-learn default (L2, C = 1) for all logistic models; gradient boosting default `HistGradientBoostingClassifier(random_state=seed)` | Tune hyperparameters | The deployed model uses these defaults; no tuning means no tuning leakage. No hyperparameter search is run for any model. |
| D10 | **Primary decision rule.** An alternative model counts as *better than the baseline model M3* only if (a) its mean accuracy over the 10 splits exceeds M3's by more than one standard deviation of M3's split-to-split accuracy, **and** (b) the 95 percent paired bootstrap interval of the mean difference excludes zero. It counts as *not separable* if only (b) holds, and as *worse* if the interval lies below zero. | Single split; p-values | A single-split difference smaller than the spread between splits is not an improvement. |
| D11 | Paired bootstrap: B = 1000 replicates; in each replicate and each split the held-out passengers are resampled with replacement (resampling unit = passenger, valid because rows are independent), the paired accuracy difference is computed, and differences are averaged over the 10 splits | Bootstrap over splits | Captures test-sample variability only; training-set variability is not captured and is stated as a limitation. |
| D12 | Learning curve: 10, 25, 50, 75, 100 percent of each training fold (stratified row subsample, same 10 splits, fixed test fold) for M2 and M5 | Fewer sizes | Needed to justify the sample size. The full source equals the working sample, so no larger point exists; this limit is stated. |
| D13 | Feature importance: permutation importance of the **selected (deployed) model M2** on the held-out fold, 5 shuffles per feature per split, 10 splits, metric = drop in accuracy; each original column is permuted as a unit (one-hot dummies of one categorical column move together) | Coefficients; built-in importance | Permutation importance is model-agnostic, uses held-out data, and treats grouped encodings correctly. Importance for M5 is computed the same way for the appendix. |
| D14 | Novel contribution (Stage 4): leave-one-group-out generalisation over four grouping variables (Type of Travel, Class, Customer Type, Gender; 9 folds in total) for M0, M1, M2, M5; ablation (a) with the grouping variable as a feature, (b) with it removed, (c) in-distribution reference on the same group's rows from the Stage 2 splits; error analysis by predicted-positive rate versus actual rate | Only Type of Travel (2 folds) | The earlier work used only 2 folds. Nine folds make the claim less dependent on one variable. |
| D15 | Stage list: Stage 1 reproduction; Stage 2 reference baselines, model comparison, learning curve and importance; Stage 3 improvement experiment (paired comparison against M3 under D10); Stage 4 novel contribution (D14). Four stages because the work really has these four distinct purposes. | Three or five stages | Each stage has its own purpose, inputs and result file. |
| D16 | Software facts that could not be observed (deploy job timing, public-network latency) are written "not measured"; the latency of the live API is measured from the instance itself over AWS Systems Manager and labelled as such | Estimating | Truth over completeness. |

## Departures from plan and reconciliation with earlier numbers

No decision D1 to D16 was changed after seeing results. The following numbers differ from values already in the repository (`docs/FINDINGS.md`, `analysis.json`); both are kept here.

| Quantity | Earlier value (source) | New value (`reports/results/`) | Cause |
|---|---|---|---|
| Original-feature logistic regression accuracy | 87.66 percent, one 80/20 holdout of `train.csv` | 87.52 percent mean, SD 0.19 pp, 10 splits of the pooled 129,880 rows | Different protocol and data (pooled, repeated). A single split is one draw from this spread. |
| Same model, official partition | 87.1882 percent | 87.19 percent (reproduced) | None; identical protocol. |
| Unseen Business-travel group, accuracy | 56.44 percent (trained on `train.csv` only, 71,655 test rows) | 55.2 percent (trained on pooled rows outside the group, 89,693 test rows) | New file pooling and larger held-out group; the model with the grouping variable present has an all-zero dummy for the unseen level. |
| Unseen Personal-travel group, accuracy | 49.38 percent (32,249 rows) | 49.5 percent (40,187 rows) | Same cause. |
| In-sample accuracy of logistic regression with TOTAL on all rows | not computed | 87.45 percent | New (baseline paper: 87.5 percent). |

The new values are the ones reproducible with one command and are the ones used in the manuscript; the older values are quoted only where the text says so.


## Post-review corrections (2026-12-21, review round 1)

Five independent reviews of the compiled manuscript led to these changes; none altered a result file.

| Finding | Change |
|---|---|
| D8 said PCA replaced the baseline's factor analysis. The baseline text (its Section 4.1.5) shows its ten factors were extracted by principal components and then rotated orthogonally. An orthogonal rotation does not change a fitted logistic model, so M4 is a close analogue, not a different method. | The paper now says so; the 0.62-point gap to the baseline's 85.0 percent is attributed to the baseline's variable selection and handling of correlated ratings, not to the method, and is stated as not separable. |
| The baseline's "21 variables" are forward-selected; its Table 14 lists 20 variables plus a constant. | "All variables" removed from the paper. |
| The baseline study describes no hold-out and its Tables 13 and 15 sum to 129,880. | The paper says its figures are "consistent with" in-sample evaluation. |
| Prose claims about unseen groups were stronger than Table VII (for example "predicted share always between prior and truth", "both models lose most accuracy for class"). | Rewritten from the Stage 4 file: five of nine folds have the predicted share closer to the training share; economy classes and gender transfer well; boosting wins 8 of 9 folds; both models are below the majority rule for disloyal customers. |
| The gender control: removing the grouping variable raises M2 accuracy by about 2 points for gender, so the unseen-level encoding costs a few points. | Stated in the paper (at most 4.2 points in any fold). |
| Table V row M2 versus M3 printed an interval [0.00, 0.01] although the interval spans zero. | Printed with three decimals. |
| The combined workflow does not gate the PHP image: `backend-cd.yml` needs only its own tests. | Paper now says the gate covers the frontend image and the SSH job, lists the gap in the Limitations and Future Work. The workflow was not changed (verify-and-report rule). |
| Observed software facts were not in the repository (21 December instance state, Systems Manager access error, third Ansible run, workflow timing, unit-test counts). | Saved as `docs/evidence/ec2_state_2026-12-21.txt`, `ssm_access_denied_2026-12-21.txt`, `ansible_run_output.txt` (run 3 appended), `cd_to_watchtower_timing.txt`, `unit_tests_2026-12-21.txt`. |
| Reference corrections (volume/issue of Hong 2023, print year 2010 of Ben-David et al., author capitalisation, journal abbreviation, acronym protection, Kaggle author). Kaiser (1974) removed because its cited claim could not be confirmed from the record. | `paper/build_bib.py`; 34 references. |
| Related Work statements about three unread, title-only studies and about "the records used here". | Reduced to what the titles and abstracts state; Table I cells marked n.r. |

## Post-review corrections (round 2 and final acceptance review)

| # | Finding | Change |
|---|---------|--------|
| A1 | `flushend` reordered the reference list | Package removed; references print [1]–[34] in citation order |
| A2 | `--build` printed as an en dash | Written as `-{}-build` |
| A3 | "No number typed by hand" overclaimed | Now "every experimental number" (IV-I, Conclusion) |
| A4 | Baseline PCA included TOTAL (baseline Table 4: Total loads on Fac1 and Fac2) and kept both wifi and booking ratings | IV-B and V-A list TOTAL among the baseline's factor inputs; the removed-rating explanation was dropped |
| A5 | Fig. 9 showed component CI feeding the E2E gate | The workflows run in parallel; arrows removed and the skipped SSH deploy job added as a dashed box |
| A6 | Table VII lacked an M5 in-distribution column | "M5 seen" added; "Rows" renamed "Held-out rows" |
| A7 | Conclusion stated live service in present tense | Past tense with observation dates (18 and 21 December 2026) |
| A8 | Contribution numbering differed between Intro and Conclusion | Ordinals removed from the Conclusion |
| A9 | IV-C said baseline reports only accuracy | Now "overall and class-wise percentage correct" |
| A10 | "Ranking was stable" overclaimed | "The leading three inputs were stable across the ten splits" |
| A11 | Table I This-study range reversed | "49.5–55.2% for withheld travel groups" |
| A12 | "Groups that are dissatisfied" imprecise | "Groups whose satisfaction rate is below/above that of the training passengers" |
| A13 | Long monospace paths caused underfull lines | `\path{}` used; ragged-right cells in Tables I and VI; log has no warnings |
| A14 | Figure label consistency | Lower-case level names in Figs. 6–7 matching Table VII; all nine points labelled in Fig. 7; Fig. 1 says "TOTAL only in M3" |
| A15 | Unsupported claim about more splits in IV-D | Replaced by the statement that the paired bootstrap carries test-sample uncertainty |
