* Replacement Table 2: descriptive observed-speaker before/after comparison.
* Set Stata's working directory to this package folder, then run this file.
* No external Stata packages required. Stata 15 or later.
version 15
clear all
set more off
capture log close
log using "table2_stata.log", text replace
import delimited using "chair_at_speech_sample.csv", clear varnames(1) case(preserve)
isid num
assert _N == 1655
assert post20080915 == (date >= 20080915)
assert !missing(KL_base_to_row,post20080915,chair_at_speech,pre_meeting_7d,post_meeting_7d)
encode speaker, gen(speaker_fe)
bysort speaker_fe: egen byte post_min = min(post20080915)
bysort speaker_fe: egen byte post_max = max(post20080915)
gen byte observed_both = post_min == 0 & post_max == 1
egen byte speaker_tag = tag(speaker_fe)
count if speaker_tag
assert r(N) == 99

* Full-sample benchmark checks, not columns in the replacement Table 2.
regress KL_base_to_row post20080915 i.speaker_fe, vce(cluster speaker_fe)
assert abs(_b[post20080915] - .7451889230914588) < 1e-7
estimates store full_unadjusted
regress KL_base_to_row post20080915 chair_at_speech pre_meeting_7d post_meeting_7d i.speaker_fe, vce(cluster speaker_fe)
assert abs(_b[post20080915] - .7267920736033258) < 1e-7
estimates store full_adjusted

keep if observed_both
assert _N == 453
count if speaker_tag
assert r(N) == 17
count if post20080915 == 0
assert r(N) == 231
count if post20080915 == 1
assert r(N) == 222
tempfile restricted
save `restricted'

tempname results
postfile `results' str24 model str30 term double coefficient se p ci_low ci_high n clusters using "table2_stata_results.dta", replace
forvalues spec = 1/2 {
    if `spec' == 1 {
        local model "restricted_unadjusted"
        local cov "post20080915"
    }
    else {
        local model "restricted_adjusted"
        local cov "post20080915 chair_at_speech pre_meeting_7d post_meeting_7d"
    }
    regress KL_base_to_row `cov' i.speaker_fe, vce(cluster speaker_fe)
    assert e(N) == 453
    assert e(N_clust) == 17
    assert e(df_r) == 16
    if `spec' == 1 {
        assert abs(_b[post20080915] - .7451889230914588) < 1e-7
        assert abs(_se[post20080915] - .10460425445080564) < 1e-7
    }
    else {
        assert abs(_b[post20080915] - .7049465789496316) < 1e-7
        assert abs(_se[post20080915] - .10770302941679638) < 1e-7
    }
    estimates store table2_col`spec'
    foreach term of local cov {
        scalar cb_p = 2*ttail(e(df_r),abs(_b[`term']/_se[`term']))
        scalar cb_crit = invttail(e(df_r),.025)
        post `results' ("`model'") ("`term'") (_b[`term']) (_se[`term']) (cb_p) (_b[`term']-cb_crit*_se[`term']) (_b[`term']+cb_crit*_se[`term']) (e(N)) (e(N_clust))
    }
}
postclose `results'
estimates table table2_col1 table2_col2, b(%9.6f) se(%9.6f) stats(N r2)
preserve
use "table2_stata_results.dta", clear
export delimited using "table2_stata_results.csv", replace
restore

* Leave out every retained speaker, in both specifications.
tempname influence
postfile `influence' str80 omitted_speaker str12 specification double coefficient se p ci_low ci_high n clusters using "leave_one_speaker_out_stata.dta", replace
levelsof speaker_fe, local(speaker_ids)
foreach g of local speaker_ids {
    local who : label (speaker_fe) `g'
    forvalues spec = 1/2 {
        if `spec' == 1 {
            local key "unadjusted"
            local cov "post20080915"
        }
        else {
            local key "adjusted"
            local cov "post20080915 chair_at_speech pre_meeting_7d post_meeting_7d"
        }
        quietly regress KL_base_to_row `cov' i.speaker_fe if speaker_fe != `g', vce(cluster speaker_fe)
        assert e(N_clust) == 16
        assert e(df_r) == 15
        scalar cb_p = 2*ttail(e(df_r),abs(_b[post20080915]/_se[post20080915]))
        scalar cb_crit = invttail(e(df_r),.025)
        post `influence' ("`who'") ("`key'") (_b[post20080915]) (_se[post20080915]) (cb_p) (_b[post20080915]-cb_crit*_se[post20080915]) (_b[post20080915]+cb_crit*_se[post20080915]) (e(N)) (e(N_clust))
    }
}
postclose `influence'
use "leave_one_speaker_out_stata.dta", clear
export delimited using "leave_one_speaker_out_stata.csv", replace
use `restricted', clear
tabulate bank post20080915
tabulate speaker post20080915
log close
* These estimates describe benchmark distance; they do not identify a crisis effect.
