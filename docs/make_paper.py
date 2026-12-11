import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "web-showcase" / "src" / "assets" / "data" / "analysis.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs" / "RESEARCH_PAPER.html"

profile = DATA["profile"]
models = DATA["modeling"]["models"]
official = DATA["modeling"].get("official_test")
factor = DATA["factor_analysis"]
generalization = DATA["modeling"].get("group_generalization")

rows = ""
for model in models:
    name = {"original_features_logistic_regression": "Original-feature logistic regression",
            "pca_10_logistic_regression": "10-component PCA + logistic regression",
            "paper_table_feature_sensitivity_with_TOTAL": "Paper-table sensitivity + TOTAL"}[model["name"]]
    cv = model["cross_validation"]["metrics"]["accuracy"]
    rows += f"<tr><td>{name}</td><td>{model['accuracy']:.3%}</td><td>{model['precision_macro']:.3%}</td><td>{model['recall_macro']:.3%}</td><td>{model['roc_auc']:.4f}</td><td>{cv['mean']:.3%} ± {cv['std']:.3%}</td></tr>"

official_rows = ""
if official:
    official_names = {
        "original_features_logistic_regression": "Original-feature logistic regression",
        "pca_10_logistic_regression": "10-component PCA + logistic regression",
        "paper_table_feature_sensitivity_with_TOTAL": "Paper-table sensitivity + TOTAL",
    }
    for model in official["models"]:
        official_rows += f"<tr><td>{official_names[model['name']]}</td><td>{model['accuracy']:.2%}</td><td>{model['roc_auc']:.4f}</td><td>{model['positive_class']['f1']:.2%}</td></tr>"

paper = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Airline Customer Satisfaction: Reproducible Replication and Full-Stack Deployment</title>
<style>
@page {{ size: A4; margin: 18mm }} body {{ font-family: Arial, sans-serif; line-height: 1.42; color:#18202a; margin:0 }}
main {{ max-width:210mm; margin:auto }} h1 {{ font-size:25pt; margin:0 0 8mm }} h2 {{ font-size:15pt; margin-top:8mm; border-bottom:1px solid #ccd3da; padding-bottom:2mm }} h3 {{ font-size:12pt }}
meta {{ display:block }} .title {{ text-align:center; margin:12mm 0 10mm }} .title p {{ margin:2mm }} table {{ border-collapse:collapse; width:100%; font-size:9pt }} th,td {{ border:1px solid #aab2ba; padding:5px }} th {{ background:#edf1f4 }}
.figure {{ break-inside:avoid; margin:6mm 0 }} .figure img {{ max-width:100%; max-height:125mm }} .caption {{ font-size:9pt; color:#4d5966 }} .abstract {{ background:#f4f6f7; padding:5mm }}
.note {{ border-left:4px solid #d1794f; padding:3mm 5mm; background:#fff8f3 }} ul {{ margin-top:2mm }} .page-break {{ break-before:page }}
.references {{ font-size:9.5pt }} code {{ font-size:9pt }}
</style></head><body><main>
<section class="title"><h1>Airline Customer Satisfaction: Reproducible Replication and Full-Stack Deployment</h1>
<p><strong>Syed Abdain Tariq</strong> · Roll Number 221855</p><p><strong>Institution:</strong> Not supplied in the project requirements</p><p>Semester VII · DevOps Laboratory · 2026</p></section>

<h2>Abstract</h2><div class="abstract"><p>This study audits and reproduces a study of airline passenger satisfaction using the supplied training file of {profile['rows']:,} records. The outcome is binary: satisfied versus neutral or dissatisfied. A leakage-controlled logistic regression using a 20% stratified holdout reached {models[0]['accuracy']:.2%} accuracy and 0.9281 ROC-AUC. A 10-component PCA comparison reached {models[1]['accuracy']:.2%}. A third, explicitly labeled sensitivity model including the paper-table-derived TOTAL feature reached {models[2]['accuracy']:.2%}. These computed scores do not claim exact replication because the official test CSV and original evaluation protocol are absent. A Flask REST API and Angular interface were deployed locally with Docker Compose, and GitHub Actions was configured to test and build the containers. The work also provides honest negative findings: the factor-analysis estimator did not converge and no common-factor predictive score is reported.</p></div>

<h2>1. Introduction</h2><p>Passenger satisfaction is operationally relevant, but data-mining reports must distinguish predictive association from causal effect and reported values from independently verified results. This project used the 2023 article by Yifei Wang as the base study, while retaining caveats about split method and factor extraction.</p>

<h2>2. Related Work</h2><p>The supplied PDF, “Factors Affect Airline Customers’ Satisfaction: Data Mining,” reports logistic regression results using original variables and factors, and reports 87.5% and 85.0% accuracy, respectively. It also reports KMO = 0.274 and 81.268% variance for 10 factors. These values are cited as paper-reported findings, not reproduced results. The PDF was opened and checked in this project.</p>

<h2>3. Data</h2><p>The supplied CSV contains {profile['rows']:,} rows and {profile['columns_in_source']} source columns. There are {profile['class_counts']['satisfied']:,} satisfied records and {profile['class_counts']['neutral or dissatisfied']:,} neutral-or-dissatisfied records. Arrival Delay in Minutes contains 310 missing values. The index-like first column and passenger id were excluded. Exact duplicate source rows were not found.</p>

<h2>4. Methods</h2><h3>Preprocessing and evaluation</h3><p>The positive class was satisfied (1); neutral or dissatisfied was 0. The workflow used a 20% stratified holdout with seed 42, followed by three-fold stratified cross-validation. Imputation, scaling, one-hot encoding, PCA, and fitting were kept inside scikit-learn pipelines so held-out and fold data were not used to fit preprocessing parameters. Numeric and rating features were standardized. Categorical features were one-hot encoded.</p>
<h3>Models</h3><p>Models were original-feature logistic regression, 10-component PCA plus logistic regression, and a paper-table sensitivity model containing the sum of 14 service-rating columns as TOTAL. TOTAL is target-adjacent because it duplicates components; it was not used in the primary baseline.</p>

<h2>5. Results</h2><table><thead><tr><th>Model</th><th>Holdout accuracy</th><th>Macro precision</th><th>Macro recall</th><th>ROC-AUC</th><th>3-fold CV accuracy</th></tr></thead><tbody>{rows}</tbody></table>
<h3>Official supplied test set</h3><table><thead><tr><th>Model</th><th>Test accuracy</th><th>ROC-AUC</th><th>Satisfied F1</th></tr></thead><tbody>{official_rows}</tbody></table>
<div class="figure"><img src="../web-showcase/src/assets/figures/confusion_matrices.png"><div class="caption"><strong>Figure 1.</strong> Holdout confusion matrices. Generated from the saved model run.</div></div>
<div class="figure"><img src="../web-showcase/src/assets/figures/roc_curves.png"><div class="caption"><strong>Figure 2.</strong> Holdout ROC curves. Generated from the saved model run.</div></div>
<p>On 14 rating items, computed overall KMO was {factor['overall_kmo']:.4f}; Bartlett sphericity p was less than 0.001. Ten rating-item PCA components explained {factor['pca_cumulative_variance_first_10']:.2%}. The paper's reported KMO and factor procedure differ, and a 10-factor scikit-learn fit did not converge, so no factor-model score is reported.</p>

<h2>6. Discussion</h2><p>The baseline and sensitivity logistic models are close to the paper's reported original-variable accuracy. This numeric similarity is not proof of exact replication: the supplied file is only a 103,904-row training split, the paper's split and preprocessing are not fully established, and the factor methods differ. Service ratings and travel purpose show strong associations, but these findings are not causal.</p>
<h3>Unseen travel-purpose test</h3><p>The project additionally tested leave-one-travel-type-out generalization. When Business travel was held out, primary accuracy was 56.44% versus 41.74% for both baselines. When Personal Travel was held out, primary accuracy was 49.38% versus 10.17%. Mean primary accuracy was 52.91%, versus 25.95% for both simple baselines. The personal-travel result remains weak, so this is a constrained contribution rather than evidence of universal generalization.</p>

<h2>7. Limitations</h2><ul><li>The original notebook was not supplied.</li><li>Common-factor extraction did not converge under the documented test.</li><li>TOTAL is correlated with its components and may contain target-adjacent survey information.</li><li>Passenger-level inferences can be affected by dataset shifts and survey timing.</li><li>The backend's demonstration model is fitted on all supplied training records, while published research metrics use the holdout protocol.</li></ul>

<h2>8. Reproducibility</h2><pre><code>python -m pip install -r requirements.txt
python src/airline_satisfaction/analysis.py
python -m unittest discover -s tests -v
cd web-showcase
npm install
npm run build
cd ..
docker compose up --build</code></pre>

<h2>9. Deployment and DevOps</h2><p>The repository has one Angular frontend container and one Flask backend container. Docker Compose maps frontend port 4200 and backend port 5000. Docker builds, a health endpoint, a prediction endpoint, an upload endpoint, and input validation were implemented. GitHub Actions checks tests, builds container images, starts the Compose stack, checks the health endpoint and frontend, and performs a real prediction request. The workflow is CI/container-build automation, not evidence of model accuracy or public production deployment.</p>

<h2>10. Conclusion</h2><p>The project produced a transparent partial reproduction, an explicit degradation comparison with PCA, a working full-stack application, containerization, and CI automation. The strongest conclusions are limited by missing data and an unresolved factor-analysis method. No claim of first discovery is made.</p>

<h2>References</h2><div class="references"><p>Wang, Y. (2023). “Factors Affect Airline Customers’ Satisfaction: Data Mining.” <em>ECIT 2023, Atlantis Highlights in Engineering</em>, 18, 344–362. DOI: https://doi.org/10.2991/978-94-6463-210-1_43. Source PDF supplied and opened.</p><p>Project repository documentation: <code>PROJECT_AUDIT.md</code>, <code>FINDINGS.md</code>, <code>METHODOLOGY.md</code>, and <code>DATA_DICTIONARY.md</code>. These are project-generated records, not external publication sources.</p></div>
</main></body></html>"""

OUT.write_text(paper, encoding="utf-8")
print(OUT)
