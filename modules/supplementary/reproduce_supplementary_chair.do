* Supplementary model: bank/year effects, no speaker fixed effects.
* Run with this package folder as the current directory.
version 15
clear all
set more off
import delimited using "chair_at_speech_sample.csv", clear varnames(1) case(preserve) encoding("utf-8")
isid num
assert _N == 1655
encode speaker, gen(speaker_cluster)
encode bank, gen(bank_id)
gen int speech_year = floor(date/10000)
foreach chairvar in chair chair_at_speech {
    regress KL_base_to_row phdecon female `chairvar' pre_meeting_7d post_meeting_7d i.bank_id i.speech_year, vce(cluster speaker_cluster)
}
foreach bankname in fed ecb boe {
    foreach chairvar in chair chair_at_speech {
        regress KL_base_to_row phdecon female `chairvar' pre_meeting_7d post_meeting_7d i.speech_year if bank == "`bankname'", vce(cluster speaker_cluster)
    }
}
regress KL_base_to_row phdecon female chair_at_speech pre_meeting_7d post_meeting_7d i.bank_id i.speech_year if emi_predecessor == 0, vce(cluster speaker_cluster)
