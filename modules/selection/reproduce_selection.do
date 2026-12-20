* Selection sensitivity; Stata 15+, no user-written commands.
* Set the working directory to this package folder before running.
version 15
clear all
set more off
capture log close
log using "selection_stata.log", text replace
use "analysis_input_full.dta", clear
isid num
assert _N == 4946
assert post20080915 == (date >= 20080915)
encode speaker, gen(speaker_fe)
bysort speaker_fe: egen byte base_pre = max(core_cb_index_tfidf >= .20 & post20080915 == 0)
bysort speaker_fe: egen byte base_post = max(core_cb_index_tfidf >= .20 & post20080915 == 1)
gen byte original17 = base_pre & base_post
tempfile full
save `full'
tempname results
postfile `results' str12 scope double threshold n clusters crossers coefficient se p ci_low ci_high using "selection_stata_results.dta", replace
foreach cutoff in 0 .10 .15 .20 .25 .30 {
    foreach scope in pooled fed ecb boe original17 {
        use `full', clear
        if `cutoff' > 0 {
            keep if core_cb_index_tfidf >= `cutoff'
        }
        if inlist("`scope'","fed","ecb","boe") {
            keep if bank == "`scope'"
        }
        if "`scope'" == "original17" {
            keep if original17
        }
        bysort speaker_fe: egen byte pre = min(post20080915)
        bysort speaker_fe: egen byte post = max(post20080915)
        egen byte tag = tag(speaker_fe)
        count if tag & pre == 0 & post == 1
        local crossers = r(N)
        bysort speaker_fe: egen byte chair_min = min(chair_at_speech)
        bysort speaker_fe: egen byte chair_max = max(chair_at_speech)
        count if tag & chair_min < chair_max
        local role "chair_at_speech"
        if r(N) == 0 {
            local role ""
        }
        regress KL_base_to_row post20080915 `role' pre_meeting_7d post_meeting_7d i.speaker_fe, vce(cluster speaker_fe)
        if "`scope'" == "pooled" & `cutoff' == .20 {
            assert e(N) == 1655
            assert abs(_b[post20080915] - .7267920736033258) < 1e-7
        }
        if "`scope'" == "pooled" & `cutoff' == 0 {
            assert e(N) == 4946
            assert abs(_b[post20080915] - .13856782604692408) < 1e-7
        }
        scalar cb_p = 2*ttail(e(df_r),abs(_b[post20080915]/_se[post20080915]))
        scalar cb_q = invttail(e(df_r),.025)
        post `results' ("`scope'") (`cutoff') (e(N)) (e(N_clust)) (`crossers') (_b[post20080915]) (_se[post20080915]) (cb_p) (_b[post20080915]-cb_q*_se[post20080915]) (_b[post20080915]+cb_q*_se[post20080915])
    }
}
postclose `results'
use "selection_stata_results.dta", clear
export delimited using "selection_stata_results.csv", replace
list if scope == "pooled", noobs
log close
* Speaker units follow the recorded speaker labels. One unfiltered ECB speech has two authors.
* Stata may omit constant chair status where absorbed by speaker effects; see Python JSON.
* These are descriptive period associations. Do not interpret as causal crisis effects.
