* Create a new contemporaneous institutional-head indicator; preserve original chair.
* Run on original data with bank/speaker strings and date numeric YYYYMMDD.
* Coverage: 1996-2024; only Fed, ECB/EMI and BoE.
* Counterparts: Fed Board Chair, ECB President, BoE Governor, EMI President.
* Source dates and rationale: leadership_tenures.csv.
version 15
confirm string variable bank
confirm string variable speaker
confirm numeric variable date
confirm new variable chair_at_speech
confirm new variable emi_predecessor
confirm new variable chair_at_speech_strict
tempvar cb_bank cb_speaker cb_date
gen str8 `cb_bank' = lower(strtrim(bank))
gen str100 `cb_speaker' = lower(itrim(strtrim(subinstr(speaker, ".", "", .))))
gen double `cb_date' = daily(string(date, "%08.0f"), "YMD")
assert !missing(`cb_date') if inlist(`cb_bank', "fed", "ecb", "boe")
assert inrange(date, 19960101, 20241231) if inlist(`cb_bank', "fed", "ecb", "boe")
gen byte chair_at_speech = 0 if inlist(`cb_bank', "fed", "ecb", "boe")
replace chair_at_speech = 1 if `cb_bank' == "fed" & `cb_speaker' == "alan greenspan" & inrange(date, 19870811, 20060131)
replace chair_at_speech = 1 if `cb_bank' == "fed" & `cb_speaker' == "ben s bernanke" & inrange(date, 20060201, 20140131)
replace chair_at_speech = 1 if `cb_bank' == "fed" & `cb_speaker' == "janet l yellen" & inrange(date, 20140203, 20180203)
replace chair_at_speech = 1 if `cb_bank' == "fed" & `cb_speaker' == "jerome h powell" & inrange(date, 20180205, 20241231)
replace chair_at_speech = 1 if `cb_bank' == "ecb" & `cb_speaker' == "alexandre lamfalussy" & inrange(date, 19940101, 19970630)
replace chair_at_speech = 1 if `cb_bank' == "ecb" & `cb_speaker' == "willem f duisenberg" & inrange(date, 19970701, 19980531)
replace chair_at_speech = 1 if `cb_bank' == "ecb" & `cb_speaker' == "willem f duisenberg" & inrange(date, 19980601, 20031031)
replace chair_at_speech = 1 if `cb_bank' == "ecb" & `cb_speaker' == "jean-claude trichet" & inrange(date, 20031101, 20111031)
replace chair_at_speech = 1 if `cb_bank' == "ecb" & `cb_speaker' == "mario draghi" & inrange(date, 20111101, 20191031)
replace chair_at_speech = 1 if `cb_bank' == "ecb" & `cb_speaker' == "christine lagarde" & inrange(date, 20191101, 20241231)
replace chair_at_speech = 1 if `cb_bank' == "boe" & `cb_speaker' == "edward george" & inrange(date, 19930701, 20030630)
replace chair_at_speech = 1 if `cb_bank' == "boe" & `cb_speaker' == "mervyn king" & inrange(date, 20030701, 20130630)
replace chair_at_speech = 1 if `cb_bank' == "boe" & `cb_speaker' == "mark carney" & inrange(date, 20130701, 20200315)
replace chair_at_speech = 1 if `cb_bank' == "boe" & `cb_speaker' == "andrew bailey" & inrange(date, 20200316, 20241231)
gen byte emi_predecessor = (`cb_bank' == "ecb" & date < 19980601) if inlist(`cb_bank', "fed", "ecb", "boe")
gen byte chair_at_speech_strict = chair_at_speech
replace chair_at_speech_strict = . if emi_predecessor == 1
label variable chair_at_speech "Institutional head on speech date, including EMI predecessor"
label variable chair_at_speech_strict "Institutional head on date; pre-ECB EMI observations missing"
label variable emi_predecessor "ECB-labelled observation predates 1 June 1998"
tab chair chair_at_speech, missing
* No original data are saved or overwritten by this do-file.
