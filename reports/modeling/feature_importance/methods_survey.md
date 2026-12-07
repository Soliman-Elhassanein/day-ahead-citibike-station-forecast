# Feature-importance methods: literature survey

Source: an Orca research worker (Antigravity agent, dispatch `ctx_8fcd341f0884`, 2026-12-06). It surveyed primary literature and judged fit for this project. Its claims about our setup were checked: it wrongly described the split as time-ordered (v006 uses random dates), and it over-estimated training time (actual about 13 s per epoch). The reference list was not independently verified paper by paper; check a citation before using it in coursework. The methods run in EXP-037 to EXP-042 are marked ✓.

## Comparison

| Method | Question answered | Handles correlated inputs? | Fits our models? | Key citation | Run |
|---|---|---|---|---|---|
| Marginal permutation | Fixed-model reliance | No (impossible rows) | All | Breiman 2001; Fisher, Rudin & Dominici 2019 | ✓ EXP-037 |
| Conditional permutation (residual CPI, subgroups) | Unique reliance given the other inputs | Yes | All | Strobl et al. 2008; Molnar et al. 2023; Chamma et al. 2023 | ✓ EXP-038 (residual CPI) |
| Model-X knockoffs / HRT | Conditional independence test | Only if the conditional law is estimable | Poor for exact calendar links | Candès et al. 2018; Watson & Wright 2021; Tansey et al. 2022 | — |
| LOCO / group drop-and-retrain | Loss after the learner re-adapts | Groups yes; single drops shrink under proxies | All | Lei et al. 2018; Williamson et al. 2023; Verdinelli & Wasserman 2024 | ✓ EXP-039 |
| KernelSHAP / FastSHAP | Local prediction attribution | Marginal no; conditional (Aas et al.) yes, slower | Too slow at 9.5M rows | Lundberg & Lee 2017; Aas et al. 2021; Jethani et al. 2022 | — |
| GradientSHAP / DeepSHAP | Local neural attribution | Partly | Not the exact NB median (not differentiable) | Lundberg & Lee 2017; Erion et al. 2021 | — |
| SAGE | Global loss share across coalitions | Shares credit; groups limit extrapolation | All | Covert, Lundberg & Lee 2020 | ✓ EXP-041 |
| Shapley interactions (TreeSHAP-Int, SHAP-IQ) | Pairwise interactions | Same trade-off as SHAP | TreeSHAP-Int: XGBoost | Lundberg et al. 2020; Tsai et al. 2023; Fumagalli et al. 2023 | ✓ EXP-040 (XGBoost) |
| Integrated Gradients / DeepLIFT / SmoothGrad / saliency | Local gradient attribution | No | Poor (non-differentiable median) | Sundararajan et al. 2017; Shrikumar et al. 2017; Smilkov et al. 2017; Simonyan et al. 2014 | — |
| PDP / ICE | Average or per-row effect shape | No | All, biased under correlation | Friedman 2001; Goldstein et al. 2015 | — |
| ALE (1D, 2D) | On-manifold effect shape | Yes | All | Apley & Zhu 2020 | ✓ EXP-040 (1D) |
| Friedman's H-statistic | Global interaction strength | No | Superseded by ALE + TreeSHAP-Int | Friedman & Popescu 2008 | — |
| Model class reliance / Rashomon (VIC, RID) | Importance range over near-optimal models | Depends on the base measure | Empirical spread across seeds and models | Fisher et al. 2019; Dong & Rudin 2020; Donnelly et al. 2023 | ✓ EXP-042 (empirical) |
| Time-sliced / drift importance (iPFI); TFT; TimeSHAP | Importance by regime or over time | — | Regime slicing fits; TFT and TimeSHAP do not | Muschalik et al. 2023; Lim et al. 2021; Bento et al. 2021 | ✓ EXP-042 (regimes) |
| Sobol-MDA | Consistent forest importance | Yes | Random forests only | Bénard, Da Veiga & Scornet 2022 | — |

## References (as given by the worker)

- Aas, Jullum & Løland (2021), *Artificial Intelligence*, https://doi.org/10.1016/j.artint.2021.103502
- Apley & Zhu (2020), *JRSS-B*, https://doi.org/10.1111/rssb.12377
- Bénard, Da Veiga & Scornet (2022), *Biometrika*, https://arxiv.org/abs/2102.13347
- Bento et al. (2021), *KDD*, https://doi.org/10.1145/3447548.3467166
- Candès et al. (2018), *JRSS-B*, https://doi.org/10.1111/rssb.12265
- Chamma, Engemann & Thirion (2023), *NeurIPS*, https://arxiv.org/abs/2309.07593
- Covert, Lundberg & Lee (2020), *NeurIPS*, https://arxiv.org/abs/2004.00668
- Dong & Rudin (2020), *Nature Machine Intelligence*, https://doi.org/10.1038/s42256-020-00264-0
- Donnelly et al. (2023), *NeurIPS*, https://arxiv.org/abs/2309.13775
- Erion et al. (2021), *Nature Machine Intelligence*, https://doi.org/10.1038/s42256-021-00343-w
- Fisher, Rudin & Dominici (2019), *JMLR*, https://arxiv.org/abs/1801.01489
- Friedman (2001), *Annals of Statistics*, https://doi.org/10.1214/aos/1013203451
- Friedman & Popescu (2008), *Annals of Applied Statistics*, https://doi.org/10.1214/07-AOAS148
- Fumagalli et al. (2023), *NeurIPS*, https://arxiv.org/abs/2303.01179
- Goldstein et al. (2015), *JCGS*, https://doi.org/10.1080/10618600.2014.907095
- Hooker, Mentch & Zhou (2021), *Statistics and Computing*, https://doi.org/10.1007/s11222-021-10057-z
- Jethani et al. (2022), *ICLR*, https://arxiv.org/abs/2107.07436
- Lei et al. (2018), *JASA*, https://doi.org/10.1080/01621459.2017.1307116
- Lim et al. (2021), *International Journal of Forecasting*, https://doi.org/10.1016/j.ijforecast.2021.03.012
- Lundberg & Lee (2017), *NeurIPS*, https://arxiv.org/abs/1705.07874
- Lundberg et al. (2020), *Nature Machine Intelligence*, https://doi.org/10.1038/s42256-019-0138-9
- Molnar, *Interpretable Machine Learning*, https://christophm.github.io/interpretable-ml-book/
- Molnar et al. (2023), *Data Mining and Knowledge Discovery*, https://doi.org/10.1007/s10618-022-00901-9
- Muschalik et al. (2023), *Machine Learning*, https://doi.org/10.1007/s10994-023-06385-y
- Shrikumar, Greenside & Kundaje (2017), *ICML*, https://arxiv.org/abs/1704.02685
- Smilkov et al. (2017), arXiv, https://arxiv.org/abs/1706.03825
- Strobl et al. (2008), *BMC Bioinformatics*, https://doi.org/10.1186/1471-2105-9-307
- Sundararajan, Taly & Yan (2017), *ICML*, https://arxiv.org/abs/1703.01365
- Tansey et al. (2022), *JCGS*, https://doi.org/10.1080/10618600.2021.1923520
- Tsai, Yeh & Ravikumar (2023), *JMLR*, https://arxiv.org/abs/2203.00870
- Verdinelli & Wasserman (2024), *Statistical Science*, https://doi.org/10.1214/24-STS937
- Watson & Wright (2021), *Machine Learning*, https://doi.org/10.1007/s10994-021-06030-6
- Williamson et al. (2023), *JASA*, https://doi.org/10.1080/01621459.2021.2003200
