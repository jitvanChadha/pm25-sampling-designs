"""
Sampling Techniques mini-project
Design, estimation and efficiency comparison of sampling techniques
on CPCB daily PM2.5 data for Indian cities, calendar year 2019.

Run:  python analysis.py
Needs: pandas, numpy, scipy, matplotlib, openpyxl
Input: data/city_day.csv  (Kaggle: rohanrao/air-quality-data-in-india, sourced from CPCB)
Output: outputs/results.json, outputs/tables/*.csv, outputs/figures/*.png, outputs/Annexure.xlsx
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.stats as st
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "city_day.csv"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
TAB = OUT / "tables"
for p in (OUT, FIG, TAB):
    p.mkdir(parents=True, exist_ok=True)

YEAR = 2019            # survey year (population)
PRIOR_YEAR = 2018      # previous year, used as prior information for planning
LIMIT = 60.0           # NAAQS 24-hour PM2.5 standard, ug/m3
D_TARGET = 5.0         # target margin of error for the mean, ug/m3
SEED = 2026
R_SIM = 500            # Monte Carlo repetitions
Z = st.norm.ppf(0.975)
rng = np.random.default_rng(SEED)

# chart styling (reference palette, light mode)
C_BLUE, C_ORANGE, C_AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.bbox": "tight",
})


def season(m):
    """IMD seasons."""
    if m <= 2:
        return "Winter (Jan-Feb)"
    if m <= 5:
        return "Pre-monsoon (Mar-May)"
    if m <= 9:
        return "Monsoon (Jun-Sep)"
    return "Post-monsoon (Oct-Dec)"


SEASON_ORDER = ["Winter (Jan-Feb)", "Pre-monsoon (Mar-May)", "Monsoon (Jun-Sep)", "Post-monsoon (Oct-Dec)"]


def r(x, k=4):
    return None if x is None else float(round(float(x), k))


# --------------------------------------------------------------------------
# 1. Frame preparation
# --------------------------------------------------------------------------
raw = pd.read_csv(DATA, parse_dates=["Date"])
yr = raw[raw.Date.dt.year == YEAR]
pop = yr[yr["PM2.5"].notna()][["City", "Date", "PM2.5", "AQI_Bucket"]].copy()
pop = pop.sort_values(["City", "Date"]).reset_index(drop=True)   # listed order: city code, then date
pop.insert(0, "unit_id", np.arange(1, len(pop) + 1))
pop["y"] = pop["PM2.5"].astype(float)
pop["a"] = (pop.y > LIMIT).astype(int)                          # 1 if NAAQS breached
pop["month"] = pop.Date.dt.month
pop["season"] = pop.month.map(season)
pop["cluster"] = pop.City + " | " + pop.Date.dt.strftime("%m-%b")

N = len(pop)
y_all = pop.y.to_numpy()
a_all = pop.a.to_numpy()
Ybar = y_all.mean()
Ytot = y_all.sum()
P = a_all.mean()
S2 = y_all.var(ddof=1)
sigma2 = y_all.var(ddof=0)

prior = raw[(raw.Date.dt.year == PRIOR_YEAR) & raw["PM2.5"].notna()].copy()
prior["season"] = prior.Date.dt.month.map(season)
S_prior = prior["PM2.5"].std(ddof=1)
P_prior = (prior["PM2.5"] > LIMIT).mean()
Sh_prior = prior.groupby("season")["PM2.5"].std(ddof=1).reindex(SEASON_ORDER)

frame_log = {
    "raw_rows": int(len(raw)), "raw_cities": int(raw.City.nunique()),
    "rows_2019": int(len(yr)), "missing_pm25_2019": int(yr["PM2.5"].isna().sum()),
    "cities_2019_with_data": int(pop.City.nunique()),
    "cities_no_2019_data": sorted(set(raw.City) - set(pop.City)),
    "N": int(N), "zero_or_below_1": int((pop.y < 1).sum()),
    "above_500": pop[pop.y > 500][["City", "Date", "y"]].assign(Date=lambda d: d.Date.dt.strftime("%Y-%m-%d")).to_dict("records"),
    "days_per_city": pop.City.value_counts().sort_index().to_dict(),
}
truth = {"mean": r(Ybar), "total": r(Ytot, 1), "P": r(P), "S2": r(S2), "S": r(np.sqrt(S2)),
         "sigma2": r(sigma2), "skew": r(st.skew(y_all)), "kurtosis": r(st.kurtosis(y_all)),
         "median": r(np.median(y_all)), "min": r(y_all.min()), "max": r(y_all.max()),
         "exceed_days": int(a_all.sum())}

# --------------------------------------------------------------------------
# 2. Sample size determination (prior information from 2018)
# --------------------------------------------------------------------------
def n_for_mean(S, d, N):
    n0 = (Z * S / d) ** 2
    return n0, n0 / (1 + n0 / N)


def n_for_prop(Pp, d, N):
    n0 = Z ** 2 * Pp * (1 - Pp) / d ** 2
    return n0, n0 / (1 + n0 / N)


ss_rows = []
for d in [3, 4, 5, 6, 8, 10]:
    n0, n1 = n_for_mean(S_prior, d, N)
    ss_rows.append({"margin_d": d, "rel_margin_pct": r(100 * d / prior["PM2.5"].mean(), 1),
                    "n0_SRSWR": int(np.ceil(n0)), "n_SRSWOR": int(np.ceil(n1))})
n0_req, n_req = n_for_mean(S_prior, D_TARGET, N)
n_req = int(np.ceil(n_req))
divisors = [m for m in range(1, N + 1) if N % m == 0]
n = 446                      # nearest divisor of N to the requirement -> k = N/n is an integer
assert N % n == 0
k = N // n
f = n / N
achieved_d = Z * S_prior * np.sqrt((1 - f) / n)
np0, np_req = n_for_prop(P_prior, 0.05, N)
achieved_dp = Z * np.sqrt(P_prior * (1 - P_prior) * (N - n) / ((N - 1) * n))
sample_size = {
    "S_prior": r(S_prior), "mean_prior": r(prior["PM2.5"].mean()), "P_prior": r(P_prior),
    "N_prior": int(len(prior)), "d_target": D_TARGET, "n0": r(n0_req, 1), "n_required": n_req,
    "divisors_near": [m for m in divisors if 300 <= m <= 1000], "n": n, "k": k, "f": r(f),
    "fpc": r(1 - f), "achieved_margin": r(achieved_d, 3),
    "n_prop_required": int(np.ceil(np_req)), "achieved_margin_prop": r(achieved_dp, 4),
    "table": ss_rows,
}
pd.DataFrame(ss_rows).to_csv(TAB / "sample_size.csv", index=False)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def pack(mean, v_mean, p, v_p, fpc, extra=None):
    se, sep = np.sqrt(v_mean), np.sqrt(v_p)
    d = {"mean": r(mean), "var_mean": r(v_mean, 6), "se_mean": r(se),
         "ci_mean": [r(mean - Z * se), r(mean + Z * se)],
         "total": r(N * mean, 1), "var_total": r(N ** 2 * v_mean, 1), "se_total": r(N * se, 1),
         "ci_total": [r(N * (mean - Z * se), 1), r(N * (mean + Z * se), 1)],
         "p": r(p), "var_p": r(v_p, 8), "se_p": r(sep), "ci_p": [r(p - Z * sep), r(p + Z * sep)],
         "fpc": r(fpc), "abs_err_mean": r(abs(mean - Ybar)), "abs_err_p": r(abs(p - P)),
         "covers_mean": bool(mean - Z * se <= Ybar <= mean + Z * se),
         "covers_p": bool(p - Z * sep <= P <= p + Z * sep)}
    if extra:
        d.update(extra)
    return d


def est_srswor(idx):
    y, a = y_all[idx], a_all[idx]
    m = len(idx); ff = m / N
    p = a.mean()
    return y.mean(), (1 - ff) * y.var(ddof=1) / m, p, (1 - ff) * p * (1 - p) / (m - 1)


def est_srswr(idx):
    y, a = y_all[idx], a_all[idx]
    m = len(idx); p = a.mean()
    return y.mean(), y.var(ddof=1) / m, p, p * (1 - p) / (m - 1)


# --------------------------------------------------------------------------
# Unit 1: SRSWOR and SRSWR
# --------------------------------------------------------------------------
V_wor = (1 - f) * S2 / n
V_wr = sigma2 / n
PQ = P * (1 - P)
Vp_wor = (N - n) / (N - 1) * PQ / n
Vp_wr = PQ / n

idx_wor = np.sort(rng.choice(N, n, replace=False))
idx_wr = np.sort(rng.choice(N, n, replace=True))
u1 = {
    "true": {"V_wor": r(V_wor, 6), "V_wr": r(V_wr, 6), "SE_wor": r(np.sqrt(V_wor)), "SE_wr": r(np.sqrt(V_wr)),
             "RE_wor_over_wr": r(V_wr / V_wor), "Vp_wor": r(Vp_wor, 8), "Vp_wr": r(Vp_wr, 8),
             "RE_p": r(Vp_wr / Vp_wor)},
    "srswor": pack(*est_srswor(idx_wor), fpc=1 - f, extra={"s2": r(y_all[idx_wor].var(ddof=1))}),
    "srswr": pack(*est_srswr(idx_wr), fpc=1.0, extra={"s2": r(y_all[idx_wr].var(ddof=1)),
                                                      "distinct_units": int(len(np.unique(idx_wr)))}),
}

# --------------------------------------------------------------------------
# Unit 2: Stratified (strata = IMD seasons)
# --------------------------------------------------------------------------
g = pop.groupby("season")
strata = pd.DataFrame({
    "N_h": g.size(), "Ybar_h": g.y.mean(), "S_h": g.y.std(ddof=1), "P_h": g.a.mean(),
}).reindex(SEASON_ORDER)
strata["W_h"] = strata.N_h / N
strata["S_h_prior"] = Sh_prior.values


def largest_remainder(weights, total):
    w = np.asarray(weights, float) / np.sum(weights) * total
    base = np.floor(w).astype(int)
    rem = total - base.sum()
    base[np.argsort(-(w - base))[:rem]] += 1
    return base


strata["n_prop"] = largest_remainder(strata.N_h, n)
strata["n_neyman"] = largest_remainder(strata.N_h * strata.S_h_prior, n)       # planned from 2018 S_h
strata["n_neyman_true"] = largest_remainder(strata.N_h * strata.S_h, n)        # ideal (true 2019 S_h)


def v_strat(nh):
    return float(np.sum(strata.W_h ** 2 * (1 - nh / strata.N_h) * strata.S_h ** 2 / nh))


def vp_strat(nh):
    PhQh = strata.P_h * (1 - strata.P_h)
    return float(np.sum(strata.W_h ** 2 * (strata.N_h - nh) / (strata.N_h - 1) * PhQh / nh))


V_prop, V_ney, V_ney_true = v_strat(strata.n_prop), v_strat(strata.n_neyman), v_strat(strata.n_neyman_true)
Vp_prop, Vp_ney = vp_strat(strata.n_prop), vp_strat(strata.n_neyman)
season_index = {s: np.where(pop.season.to_numpy() == s)[0] for s in SEASON_ORDER}


def draw_strat(nh_vec):
    return {s: np.sort(rng.choice(season_index[s], int(nh), replace=False)) for s, nh in zip(SEASON_ORDER, nh_vec)}


def est_strat(samp):
    mean = v = p = vp = 0.0
    for s in SEASON_ORDER:
        idx = samp[s]; Nh = len(season_index[s]); nh = len(idx); Wh = Nh / N
        yh, ah = y_all[idx], a_all[idx]
        ph = ah.mean()
        mean += Wh * yh.mean(); v += Wh ** 2 * (1 - nh / Nh) * yh.var(ddof=1) / nh
        p += Wh * ph; vp += Wh ** 2 * (1 - nh / Nh) * ph * (1 - ph) / (nh - 1)
    return mean, v, p, vp


samp_prop = draw_strat(strata.n_prop)
samp_ney = draw_strat(strata.n_neyman)
u2 = {
    "strata": strata.reset_index().rename(columns={"season": "stratum"}).round(4).to_dict("records"),
    "true": {"V_srs": r(V_wor, 6), "V_prop": r(V_prop, 6), "V_neyman": r(V_ney, 6), "V_neyman_true": r(V_ney_true, 6),
             "gain_prop_pct": r(100 * (V_wor - V_prop) / V_prop, 2), "gain_neyman_pct": r(100 * (V_wor - V_ney) / V_ney, 2),
             "gain_neyman_over_prop_pct": r(100 * (V_prop - V_ney) / V_ney, 2),
             "Vp_prop": r(Vp_prop, 8), "Vp_neyman": r(Vp_ney, 8),
             "gain_p_prop_pct": r(100 * (Vp_wor - Vp_prop) / Vp_prop, 2), "gain_p_neyman_pct": r(100 * (Vp_wor - Vp_ney) / Vp_ney, 2)},
    "prop": pack(*est_strat(samp_prop), fpc=1 - f),
    "neyman": pack(*est_strat(samp_ney), fpc=1 - f),
}
strata.to_csv(TAB / "strata.csv")

# --------------------------------------------------------------------------
# Unit 3: Systematic sampling (N = nk), frame ordered City -> Date
# --------------------------------------------------------------------------
def sys_samples(values, kk):
    """Return a (kk, N/kk) array: row r = systematic sample with start r+1."""
    return values.reshape(-1, kk).T


sysY = sys_samples(y_all, k)          # 16 x 446
sysA = sys_samples(a_all, k)
sys_means = sysY.mean(axis=1)
sys_props = sysA.mean(axis=1)
V_sys = float(np.mean((sys_means - Ybar) ** 2))
Vp_sys = float(np.mean((sys_props - P) ** 2))
S2_wsy = float(np.sum((sysY - sys_means[:, None]) ** 2) / (k * (n - 1)))
V_sys_identity = (N - 1) / N * S2 - k * (n - 1) / N * S2_wsy
rho_wsy = (V_sys / (S2 / n * (N - 1) / N) - 1) / (n - 1)       # intraclass corr. within systematic samples


def est_sys(start):
    i = start - 1
    y, a = sysY[i], sysA[i]
    p = a.mean()
    v_srs = (1 - f) * y.var(ddof=1) / n
    vp_srs = (1 - f) * p * (1 - p) / (n - 1)
    v_sd = (1 - f) / n * np.sum(np.diff(y) ** 2) / (2 * (n - 1))          # successive differences
    vp_sd = (1 - f) / n * np.sum(np.diff(a) ** 2) / (2 * (n - 1))
    return y.mean(), v_srs, p, vp_srs, v_sd, vp_sd


start = int(rng.integers(1, k + 1))
m_, vsrs_, p_, vpsrs_, vsd_, vpsd_ = est_sys(start)

k_effect = []
for kk in [8, 16, 32]:
    nn = N // kk
    means = sys_samples(y_all, kk).mean(axis=1)
    Vs = float(np.mean((means - Ybar) ** 2)); Vr = (1 - nn / N) * S2 / nn
    k_effect.append({"k": kk, "n": nn, "V_sys": r(Vs, 6), "V_srs": r(Vr, 6), "RE_vs_SRS": r(Vr / Vs),
                     "min_mean": r(means.min()), "max_mean": r(means.max())})
# alternative ordering: Date -> City (same k)
y_alt = pop.sort_values(["Date", "City"]).y.to_numpy()
means_alt = sys_samples(y_alt, k).mean(axis=1)
V_sys_alt = float(np.mean((means_alt - Ybar) ** 2))
# random ordering (benchmark: systematic on a shuffled list behaves like SRS)
y_shuf = rng.permutation(y_all)
V_sys_shuf = float(np.mean((sys_samples(y_shuf, k).mean(axis=1) - Ybar) ** 2))

# ANOVA with the k systematic samples as groups
grand = Ybar
SSB_sys = n * np.sum((sys_means - grand) ** 2)
SSW_sys = np.sum((sysY - sys_means[:, None]) ** 2)
df_b, df_w = k - 1, N - k
F_sys = (SSB_sys / df_b) / (SSW_sys / df_w)
anova_sys = {"SSB": r(SSB_sys, 2), "SSW": r(SSW_sys, 2), "SST": r(SSB_sys + SSW_sys, 2), "df_b": df_b, "df_w": df_w,
             "MSB": r(SSB_sys / df_b, 3), "MSW": r(SSW_sys / df_w, 3), "F": r(F_sys), "p": r(st.f.sf(F_sys, df_b, df_w), 6),
             "S2_wsy": r(S2_wsy), "S2": r(S2)}

u3 = {
    "k": k, "start": start, "order": "City (alphabetical) then Date",
    "all_means": [r(x) for x in sys_means], "all_props": [r(x) for x in sys_props],
    "true": {"V_sys": r(V_sys, 6), "V_sys_identity": r(V_sys_identity, 6), "V_srs": r(V_wor, 6),
             "RE_vs_SRS": r(V_wor / V_sys), "RE_vs_prop": r(V_prop / V_sys), "RE_vs_neyman": r(V_ney / V_sys),
             "Vp_sys": r(Vp_sys, 8), "RE_p_vs_SRS": r(Vp_wor / Vp_sys), "S2_wsy": r(S2_wsy), "rho_wsy": r(rho_wsy, 5),
             "V_sys_alt_order": r(V_sys_alt, 6), "RE_alt_order": r(V_wor / V_sys_alt),
             "V_sys_shuffled": r(V_sys_shuf, 6), "RE_shuffled": r(V_wor / V_sys_shuf),
             "range_means": [r(sys_means.min()), r(sys_means.max())]},
    "k_effect": k_effect,
    "anova": anova_sys,
    "est": pack(m_, vsd_, p_, vpsd_, fpc=1 - f, extra={"var_mean_srs_formula": r(vsrs_, 6),
                                                        "se_mean_srs_formula": r(np.sqrt(vsrs_)),
                                                        "var_p_srs_formula": r(vpsrs_, 8)}),
}
pd.DataFrame({"start": np.arange(1, k + 1), "mean": sys_means, "prop": sys_props}).to_csv(TAB / "systematic_all_samples.csv", index=False)
pd.DataFrame(k_effect).to_csv(TAB / "systematic_k_effect.csv", index=False)

# --------------------------------------------------------------------------
# Unit 4: Cluster sampling (clusters = city-months)
# --------------------------------------------------------------------------
cl = pop.groupby("cluster").agg(City=("City", "first"), month=("month", "first"), M_i=("y", "size"),
                                Y_i=("y", "sum"), A_i=("a", "sum"), mean_i=("y", "mean")).reset_index()
cl = cl.sort_values(["City", "month"]).reset_index(drop=True)
Ncl = len(cl)
Mbar = N / Ncl
ncl = int(round(n / Mbar))
fc = ncl / Ncl
Mi, Yi, Ai = cl.M_i.to_numpy(float), cl.Y_i.to_numpy(), cl.A_i.to_numpy(float)
S2_r = np.sum((Yi - Ybar * Mi) ** 2) / (Ncl - 1)
S2_rp = np.sum((Ai - P * Mi) ** 2) / (Ncl - 1)
V_cl = (1 - fc) / (ncl * Mbar ** 2) * S2_r
Vp_cl = (1 - fc) / (ncl * Mbar ** 2) * S2_rp
n_eff = ncl * Mbar
V_srs_eff = (1 - n_eff / N) * S2 / n_eff
Vp_srs_eff = (N - n_eff) / (N - 1) * PQ / n_eff
# unbiased estimator of total: variance of cluster totals
V_tot_unb = Ncl ** 2 * (1 - fc) / ncl * np.var(Yi, ddof=1)

# ANOVA with clusters as groups (population) -> ICC
cl_id = pop.cluster.map({c: i for i, c in enumerate(cl.cluster)}).to_numpy()
cl_means = cl.mean_i.to_numpy()
SSB_cl = float(np.sum(Mi * (cl_means - Ybar) ** 2))
SSW_cl = float(np.sum((y_all - cl_means[cl_id]) ** 2))
dfb_cl, dfw_cl = Ncl - 1, N - Ncl
MSB_cl, MSW_cl = SSB_cl / dfb_cl, SSW_cl / dfw_cl
m0 = (N - np.sum(Mi ** 2) / N) / (Ncl - 1)
icc = (MSB_cl - MSW_cl) / (MSB_cl + (m0 - 1) * MSW_cl)
F_cl = MSB_cl / MSW_cl
deff_formula = 1 + (Mbar - 1) * icc

pick = np.sort(rng.choice(Ncl, ncl, replace=False))


def est_cluster(pk):
    y_i, a_i, m_i = Yi[pk], Ai[pk], Mi[pk]
    mean = y_i.sum() / m_i.sum()
    p = a_i.sum() / m_i.sum()
    nc = len(pk)
    v = (1 - nc / Ncl) / (nc * Mbar ** 2) * np.sum((y_i - mean * m_i) ** 2) / (nc - 1)
    vp = (1 - nc / Ncl) / (nc * Mbar ** 2) * np.sum((a_i - p * m_i) ** 2) / (nc - 1)
    return mean, v, p, vp


cm_, cv_, cp_, cvp_ = est_cluster(pick)
tot_unb = Ncl / ncl * Yi[pick].sum()
v_tot_unb = Ncl ** 2 * (1 - fc) / ncl * np.var(Yi[pick], ddof=1)
# sample-based ANOVA / ICC from the selected clusters
sel_units = np.isin(cl_id, pick)
ys, gs = y_all[sel_units], cl_id[sel_units]
samp_groups = [ys[gs == c] for c in pick]
F_cl_s, p_cl_s = st.f_oneway(*samp_groups)
mi_s = np.array([len(x) for x in samp_groups], float)
msb_s = np.sum(mi_s * (np.array([x.mean() for x in samp_groups]) - ys.mean()) ** 2) / (ncl - 1)
msw_s = np.sum([np.sum((x - x.mean()) ** 2) for x in samp_groups]) / (len(ys) - ncl)
m0_s = (len(ys) - np.sum(mi_s ** 2) / len(ys)) / (ncl - 1)
icc_s = (msb_s - msw_s) / (msb_s + (m0_s - 1) * msw_s)

# alternative cluster definition for comparison: city-weeks (smaller clusters)
wk = pop.City + " | W" + pop.Date.dt.isocalendar().week.astype(str).str.zfill(2)
cw = pop.assign(c=wk).groupby("c").agg(M=("y", "size"), Y=("y", "sum"))
Nw, Mw = len(cw), N / len(cw)
nw = int(round(n / Mw))
Vw = (1 - nw / Nw) / (nw * Mw ** 2) * np.sum((cw.Y - Ybar * cw.M) ** 2) / (Nw - 1)
Vw_srs = (1 - nw * Mw / N) * S2 / (nw * Mw)

u4 = {
    "Ncl": Ncl, "Mbar": r(Mbar, 3), "ncl": ncl, "fc": r(fc), "n_expected": r(n_eff, 1),
    "n_realised": int(Mi[pick].sum()), "selected": cl.iloc[pick][["cluster", "M_i", "mean_i"]].round(2).to_dict("records"),
    "M_min": int(Mi.min()), "M_max": int(Mi.max()),
    "true": {"V_cl": r(V_cl, 6), "V_srs_same_n": r(V_srs_eff, 6), "RE_vs_SRS": r(V_srs_eff / V_cl),
             "deff": r(V_cl / V_srs_eff), "deff_formula": r(deff_formula), "Vp_cl": r(Vp_cl, 8),
             "RE_p_vs_SRS": r(Vp_srs_eff / Vp_cl), "V_total_unbiased": r(V_tot_unb, 1),
             "SE_total_unbiased": r(np.sqrt(V_tot_unb), 1), "SE_total_ratio": r(N * np.sqrt(V_cl), 1),
             "week_clusters": {"Ncl": Nw, "Mbar": r(Mw, 2), "ncl": nw, "V": r(Vw, 6), "RE_vs_SRS": r(Vw_srs / Vw)}},
    "anova": {"SSB": r(SSB_cl, 2), "SSW": r(SSW_cl, 2), "SST": r(SSB_cl + SSW_cl, 2), "df_b": dfb_cl, "df_w": dfw_cl,
              "MSB": r(MSB_cl, 3), "MSW": r(MSW_cl, 3), "F": r(F_cl), "p": float(st.f.sf(F_cl, dfb_cl, dfw_cl)),
              "m0": r(m0, 3), "icc": r(icc, 4),
              "sample": {"F": r(F_cl_s), "p": float(p_cl_s), "MSB": r(msb_s, 3), "MSW": r(msw_s, 3), "icc": r(icc_s, 4),
                         "df_b": ncl - 1, "df_w": int(len(ys) - ncl)}},
    "est": pack(cm_, cv_, cp_, cvp_, fpc=1 - fc, extra={"total_unbiased": r(tot_unb, 1),
                                                         "se_total_unbiased": r(np.sqrt(v_tot_unb), 1)}),
}
cl.to_csv(TAB / "clusters.csv", index=False)

# --------------------------------------------------------------------------
# ANOVA for strata (population and stratified sample) + assumption checks
# --------------------------------------------------------------------------
st_means = strata.Ybar_h.to_numpy()
SSB_st = float(np.sum(strata.N_h * (st_means - Ybar) ** 2))
SST = float(np.sum((y_all - Ybar) ** 2))
SSW_st = SST - SSB_st
L = len(SEASON_ORDER)
F_st = (SSB_st / (L - 1)) / (SSW_st / (N - L))
grp_s = [y_all[samp_prop[s]] for s in SEASON_ORDER]
F_st_s, p_st_s = st.f_oneway(*grp_s)
ys_all = np.concatenate(grp_s)
SSB_s = sum(len(x) * (x.mean() - ys_all.mean()) ** 2 for x in grp_s)
SSW_s = sum(((x - x.mean()) ** 2).sum() for x in grp_s)
lev = st.levene(*grp_s, center="median")
kw = st.kruskal(*grp_s)
grp_log = [np.log(x + 1) for x in grp_s]
F_log, p_log = st.f_oneway(*grp_log)
sh = st.shapiro(y_all[idx_wor])
anova_strata = {
    "population": {"SSB": r(SSB_st, 2), "SSW": r(SSW_st, 2), "SST": r(SST, 2), "df_b": L - 1, "df_w": N - L,
                   "MSB": r(SSB_st / (L - 1), 3), "MSW": r(SSW_st / (N - L), 3), "F": r(F_st), "p": float(st.f.sf(F_st, L - 1, N - L)),
                   "eta2": r(SSB_st / SST)},
    "sample": {"SSB": r(SSB_s, 2), "SSW": r(SSW_s, 2), "df_b": L - 1, "df_w": int(len(ys_all) - L),
               "MSB": r(SSB_s / (L - 1), 3), "MSW": r(SSW_s / (len(ys_all) - L), 3), "F": r(F_st_s), "p": float(p_st_s),
               "eta2": r(SSB_s / (SSB_s + SSW_s))},
    "checks": {"levene_W": r(lev.statistic), "levene_p": float(lev.pvalue), "kruskal_H": r(kw.statistic), "kruskal_p": float(kw.pvalue),
               "F_log": r(F_log), "p_log": float(p_log), "shapiro_W": r(sh.statistic, 4), "shapiro_p": float(sh.pvalue),
               "skew_sample": r(st.skew(y_all[idx_wor])), "skew_log_sample": r(st.skew(np.log(y_all[idx_wor] + 1)))},
}

# --------------------------------------------------------------------------
# F-tests comparing estimated variances of two designs (larger / smaller)
# --------------------------------------------------------------------------
def ftest(name_a, va, dfa, name_b, vb, dfb):
    if va < vb:
        name_a, va, dfa, name_b, vb, dfb = name_b, vb, dfb, name_a, va, dfa
    F = va / vb
    pval = min(1.0, 2 * st.f.sf(F, dfa, dfb))
    crit = st.f.ppf(0.975, dfa, dfb)
    return {"larger": name_a, "smaller": name_b, "v_larger": r(va, 6), "v_smaller": r(vb, 6),
            "df1": int(dfa), "df2": int(dfb), "F": r(F), "F_crit_two_sided": r(crit), "p": r(pval, 6),
            "reject": bool(pval < 0.05)}


vw = u1["srswor"]["var_mean"]
ftests = [
    ftest("SRSWOR", vw, n - 1, "Stratified (proportional)", u2["prop"]["var_mean"], n - L),
    ftest("SRSWOR", vw, n - 1, "Stratified (Neyman)", u2["neyman"]["var_mean"], n - L),
    ftest("Stratified (proportional)", u2["prop"]["var_mean"], n - L, "Stratified (Neyman)", u2["neyman"]["var_mean"], n - L),
    ftest("SRSWOR", vw, n - 1, "Systematic", u3["est"]["var_mean"], n - 1),
    ftest("Cluster", u4["est"]["var_mean"], ncl - 1, "SRSWOR", vw, n - 1),
]

# --------------------------------------------------------------------------
# Monte Carlo (optional extension): repeat every design R_SIM times
# --------------------------------------------------------------------------
designs = ["SRSWOR", "SRSWR", "Stratified (prop.)", "Stratified (Neyman)", "Systematic", "Cluster"]
sim = {d: {"mean": [], "cover": [], "p": [], "cover_p": []} for d in designs}
for _ in range(R_SIM):
    outs = {
        "SRSWOR": est_srswor(rng.choice(N, n, replace=False)),
        "SRSWR": est_srswr(rng.choice(N, n, replace=True)),
        "Stratified (prop.)": est_strat(draw_strat(strata.n_prop)),
        "Stratified (Neyman)": est_strat(draw_strat(strata.n_neyman)),
    }
    s_ = est_sys(int(rng.integers(1, k + 1)))
    outs["Systematic"] = (s_[0], s_[4], s_[2], s_[5])
    outs["Cluster"] = est_cluster(rng.choice(Ncl, ncl, replace=False))
    for d, (m, v, p, vp) in outs.items():
        se, sep = np.sqrt(v), np.sqrt(vp)
        sim[d]["mean"].append(m); sim[d]["p"].append(p)
        sim[d]["cover"].append(abs(m - Ybar) <= Z * se)
        sim[d]["cover_p"].append(abs(p - P) <= Z * sep)
sim_summary = []
for d in designs:
    m = np.array(sim[d]["mean"]); p = np.array(sim[d]["p"])
    sim_summary.append({"design": d, "mean_of_estimates": r(m.mean()), "bias": r(m.mean() - Ybar),
                        "empirical_SE": r(m.std(ddof=1)), "MSE": r(np.mean((m - Ybar) ** 2)),
                        "coverage_95": r(np.mean(sim[d]["cover"]), 3), "p_mean": r(p.mean()),
                        "p_empirical_SE": r(p.std(ddof=1)), "p_coverage_95": r(np.mean(sim[d]["cover_p"]), 3)})
pd.DataFrame(sim_summary).to_csv(TAB / "monte_carlo.csv", index=False)

# --------------------------------------------------------------------------
# Comparison table
# --------------------------------------------------------------------------
true_V = {"SRSWOR": V_wor, "SRSWR": V_wr, "Stratified (prop.)": V_prop, "Stratified (Neyman)": V_ney,
          "Systematic": V_sys, "Cluster": V_cl}
true_Vp = {"SRSWOR": Vp_wor, "SRSWR": Vp_wr, "Stratified (prop.)": Vp_prop, "Stratified (Neyman)": Vp_ney,
           "Systematic": Vp_sys, "Cluster": Vp_cl}
one_draw = {"SRSWOR": u1["srswor"], "SRSWR": u1["srswr"], "Stratified (prop.)": u2["prop"],
            "Stratified (Neyman)": u2["neyman"], "Systematic": u3["est"], "Cluster": u4["est"]}
comp = []
for d in designs:
    e = one_draw[d]
    vref = V_srs_eff if d == "Cluster" else V_wor
    vpref = Vp_srs_eff if d == "Cluster" else Vp_wor
    comp.append({"design": d, "mean": e["mean"], "se_mean": e["se_mean"], "ci_low": e["ci_mean"][0], "ci_high": e["ci_mean"][1],
                 "abs_err_mean": e["abs_err_mean"], "true_se": r(np.sqrt(true_V[d])), "RE_vs_SRSWOR": r(vref / true_V[d], 3),
                 "total": e["total"], "se_total": e["se_total"],
                 "p": e["p"], "se_p": e["se_p"], "ci_p_low": e["ci_p"][0], "ci_p_high": e["ci_p"][1],
                 "abs_err_p": e["abs_err_p"], "RE_p_vs_SRSWOR": r(vpref / true_Vp[d], 3)})
comp_df = pd.DataFrame(comp)
comp_df.to_csv(TAB / "comparison.csv", index=False)

# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------
# F1: distribution by season
fig, ax = plt.subplots(figsize=(7.2, 3.8))
data_s = [pop.y[pop.season == s] for s in SEASON_ORDER]
bp = ax.boxplot(data_s, tick_labels=[s.replace(" (", "\n(") for s in SEASON_ORDER], showfliers=True, patch_artist=True,
                widths=0.5, medianprops=dict(color=INK, lw=1.5),
                flierprops=dict(marker="o", ms=2.5, mfc=C_BLUE, mec="none", alpha=0.35))
for b in bp["boxes"]:
    b.set(facecolor="#cde2fb", edgecolor=C_BLUE, lw=1.2)
for i, s in enumerate(SEASON_ORDER, 1):
    ax.plot(i, strata.loc[s, "Ybar_h"], marker="D", ms=6, color=C_ORANGE, zorder=5)
ax.axhline(LIMIT, color=INK2, ls="--", lw=1.2)
ax.text(2.3, LIMIT + 5, "NAAQS 60", color=INK2, fontsize=8, ha="left")
ax.set_ylim(0, 400); ax.set_ylabel("Daily PM2.5 (µg/m³)")
ax.set_title(f"PM2.5 by IMD season, 2019 (orange diamond = stratum mean; {int((pop.y > 400).sum())} values above 400 not shown)", fontsize=9.5, loc="left")
fig.savefig(FIG / "f1_season_boxplot.png"); plt.close(fig)

# F2: city x month heatmap (cluster means)
hm = cl.pivot(index="City", columns="month", values="mean_i")
fig, ax = plt.subplots(figsize=(7.2, 6.2))
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("blue", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
cmap.set_bad("#f1f0ec")
im = ax.imshow(hm.to_numpy(), aspect="auto", cmap=cmap, vmin=0, vmax=200)
ax.set_xticks(range(12)); ax.set_xticklabels(["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
ax.set_yticks(range(len(hm))); ax.set_yticklabels(hm.index, fontsize=8)
ax.grid(False)
cb = fig.colorbar(im, ax=ax, shrink=0.7); cb.set_label("Mean PM2.5 (µg/m³), capped at 200")
ax.set_title(f"Cluster means: {Ncl} city-month clusters (grey = no data)", fontsize=10, loc="left")
fig.savefig(FIG / "f2_cluster_heatmap.png"); plt.close(fig)

# F3: relative efficiency (true variances)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
re_vals = comp_df.RE_vs_SRSWOR.to_numpy()
yy = np.arange(len(designs))[::-1]
ax.barh(yy, re_vals, height=0.55, color=C_BLUE)
ax.axvline(1, color=INK2, lw=1, ls="--")
for yi, v in zip(yy, re_vals):
    ax.text(v + 0.03, yi, f"{v:.2f}", va="center", fontsize=9, color=INK)
ax.set_yticks(yy); ax.set_yticklabels(designs)
ax.set_xlabel("Relative efficiency vs SRSWOR  (V_SRSWOR / V_design; >1 = more precise)")
ax.set_title("Efficiency of each design for the mean PM2.5 (n = 446)", fontsize=10, loc="left")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "f3_relative_efficiency.png"); plt.close(fig)

# F4: CI forest plot (one sample per design)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for yi, row in zip(yy, comp):
    ax.plot([row["ci_low"], row["ci_high"]], [yi, yi], color=C_BLUE, lw=2, solid_capstyle="round")
    ax.plot(row["mean"], yi, "o", color=C_BLUE, ms=7, mec="white", mew=1.5)
ax.axvline(Ybar, color=C_ORANGE, lw=1.5)
ax.text(Ybar + 0.3, -0.85, f"True mean {Ybar:.2f}", color=INK, fontsize=8); ax.set_ylim(-1.1, len(designs) - 0.5)
ax.set_yticks(yy); ax.set_yticklabels(designs)
ax.set_xlabel("Estimated mean PM2.5 with 95% CI (µg/m³)")
ax.set_title("One sample per design: estimate and 95% confidence interval", fontsize=10, loc="left")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "f4_ci_forest.png"); plt.close(fig)

# F5: systematic sample means by start
fig, ax = plt.subplots(figsize=(7.2, 3.2))
ax.plot(np.arange(1, k + 1), sys_means, "o-", color=C_BLUE, lw=2, ms=6)
ax.axhline(Ybar, color=C_ORANGE, lw=1.5)
ax.text(k + 0.3, Ybar, "true\nmean", color=INK, fontsize=8, va="center")
ax.set_xticks(range(1, k + 1)); ax.set_xlabel("Random start r (k = 16)"); ax.set_ylabel("Sample mean (µg/m³)")
ax.set_title(f"All {k} possible systematic samples: means range {sys_means.min():.2f} to {sys_means.max():.2f}", fontsize=10, loc="left")
fig.savefig(FIG / "f5_systematic_starts.png"); plt.close(fig)

# F6: Monte Carlo histograms (small multiples, shared x)
fig, axes = plt.subplots(2, 3, figsize=(7.4, 4.6), sharex=True, sharey=True)
allm = np.concatenate([sim[d]["mean"] for d in designs])
bins = np.linspace(allm.min(), allm.max(), 36)
for ax, d in zip(axes.ravel(), designs):
    m = np.array(sim[d]["mean"])
    ax.hist(m, bins=bins, color=C_BLUE, edgecolor="white", linewidth=0.6)
    ax.axvline(Ybar, color=C_ORANGE, lw=1.5)
    ax.set_title(f"{d}\nSE = {m.std(ddof=1):.2f}", fontsize=8.5, loc="left")
    ax.tick_params(labelsize=8)
fig.supxlabel("Estimated mean PM2.5 (µg/m³); orange line = true mean", fontsize=9)
fig.suptitle(f"Sampling distributions from {R_SIM} repetitions of each design", fontsize=10, x=0.02, ha="left")
fig.tight_layout()
fig.savefig(FIG / "f6_monte_carlo.png"); plt.close(fig)

# F7: sample size vs margin
fig, ax = plt.subplots(figsize=(7.2, 3.0))
dd = np.linspace(2.5, 12, 100)
nn = [n_for_mean(S_prior, x, N)[1] for x in dd]
ax.plot(dd, nn, color=C_BLUE, lw=2)
ax.plot(achieved_d, n, "o", color=C_ORANGE, ms=8, mec="white", mew=1.5)
ax.annotate(f"n = {n}, margin ±{achieved_d:.2f}", (achieved_d, n), xytext=(7, 1200), fontsize=9,
            arrowprops=dict(arrowstyle="-", color=INK2))
ax.set_xlabel("Margin of error d for mean PM2.5 (µg/m³, 95% confidence)"); ax.set_ylabel("Required n (SRSWOR)")
ax.set_title("Sample size for a specified precision (S from 2018 data)", fontsize=10, loc="left")
fig.savefig(FIG / "f7_sample_size.png"); plt.close(fig)

# F8: comparison of proportion estimates
fig, ax = plt.subplots(figsize=(7.2, 3.4))
for yi, row in zip(yy, comp):
    ax.plot([row["ci_p_low"] * 100, row["ci_p_high"] * 100], [yi, yi], color=C_AQUA, lw=2, solid_capstyle="round")
    ax.plot(row["p"] * 100, yi, "o", color=C_AQUA, ms=7, mec="white", mew=1.5)
ax.axvline(P * 100, color=C_ORANGE, lw=1.5)
ax.text(P * 100 + 0.3, -0.85, f"True {P*100:.2f}%", color=INK, fontsize=8); ax.set_ylim(-1.1, len(designs) - 0.5)
ax.set_yticks(yy); ax.set_yticklabels(designs)
ax.set_xlabel("Estimated % of city-days breaching the NAAQS (PM2.5 > 60) with 95% CI")
ax.set_title("Proportion of NAAQS-breach days: one sample per design", fontsize=10, loc="left")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "f8_proportion_forest.png"); plt.close(fig)

# --------------------------------------------------------------------------
# Save results + Excel annexure
# --------------------------------------------------------------------------
results = {"frame": frame_log, "truth": truth, "sample_size": sample_size, "unit1": u1, "unit2": u2, "unit3": u3,
           "unit4": u4, "anova_strata": anova_strata, "ftests": ftests, "simulation": sim_summary,
           "comparison": comp, "settings": {"year": YEAR, "limit": LIMIT, "seed": SEED, "R": R_SIM, "z": r(Z)}}
(OUT / "results.json").write_text(json.dumps(results, indent=2, default=str))

frame_cols = ["unit_id", "City", "Date", "y", "a", "season", "cluster"]
nice = {"y": "PM2.5", "a": "Exceeds_NAAQS(>60)"}


def sample_sheet(idx, extra=None):
    df = pop.iloc[idx][frame_cols].rename(columns=nice).copy()
    df["Date"] = df.Date.dt.strftime("%Y-%m-%d")
    if extra is not None:
        df.insert(0, "draw", extra)
    return df


with pd.ExcelWriter(OUT / "Annexure.xlsx", engine="openpyxl") as xw:
    pd.DataFrame({"Item": [
        "Source", "Population", "Frame order", "Variable", "Proportion", "Strata", "Clusters", "n", "Seed",
        "Sheets"], "Description": [
        "CPCB city-day air quality data (Kaggle: rohanrao/air-quality-data-in-india, file city_day.csv)",
        f"All city-days in {YEAR} with a valid PM2.5 reading: N = {N} units, {pop.City.nunique()} cities",
        "Sorted by City (alphabetical), then Date; unit_id follows this order",
        "Daily mean PM2.5 concentration (µg/m³)",
        "Share of city-days with PM2.5 > 60 µg/m³ (NAAQS 24-hour standard)",
        "IMD seasons: Winter (Jan-Feb), Pre-monsoon (Mar-May), Monsoon (Jun-Sep), Post-monsoon (Oct-Dec)",
        f"City-months: {Ncl} clusters, mean size {Mbar:.2f} days",
        f"n = {n} for every design (k = {k})", str(SEED),
        "Population_Frame, SRSWOR, SRSWR, Strat_Proportional, Strat_Neyman, Systematic, Systematic_All_Starts, Cluster_List, Cluster_Sample, Strata, Comparison, Monte_Carlo, Sample_Size"]}).to_excel(xw, sheet_name="README", index=False)
    sample_sheet(np.arange(N)).to_excel(xw, sheet_name="Population_Frame", index=False)
    sample_sheet(idx_wor).to_excel(xw, sheet_name="SRSWOR", index=False)
    sample_sheet(idx_wr).to_excel(xw, sheet_name="SRSWR", index=False)
    sample_sheet(np.concatenate([samp_prop[s] for s in SEASON_ORDER])).to_excel(xw, sheet_name="Strat_Proportional", index=False)
    sample_sheet(np.concatenate([samp_ney[s] for s in SEASON_ORDER])).to_excel(xw, sheet_name="Strat_Neyman", index=False)
    sample_sheet(np.arange(start - 1, N, k)).to_excel(xw, sheet_name="Systematic", index=False)
    pd.read_csv(TAB / "systematic_all_samples.csv").to_excel(xw, sheet_name="Systematic_All_Starts", index=False)
    cl.assign(selected=np.isin(np.arange(Ncl), pick)).to_excel(xw, sheet_name="Cluster_List", index=False)
    sample_sheet(np.where(sel_units)[0]).to_excel(xw, sheet_name="Cluster_Sample", index=False)
    strata.reset_index().to_excel(xw, sheet_name="Strata", index=False)
    comp_df.to_excel(xw, sheet_name="Comparison", index=False)
    pd.DataFrame(sim_summary).to_excel(xw, sheet_name="Monte_Carlo", index=False)
    pd.DataFrame(ss_rows).to_excel(xw, sheet_name="Sample_Size", index=False)

print(json.dumps({"N": N, "n": n, "k": k, "truth": truth, "comparison": comp_df[["design", "mean", "se_mean", "true_se", "RE_vs_SRSWOR", "p", "RE_p_vs_SRSWOR"]].to_dict("records"),
                  "icc": u4["anova"]["icc"], "sim": sim_summary}, indent=1, default=str))
