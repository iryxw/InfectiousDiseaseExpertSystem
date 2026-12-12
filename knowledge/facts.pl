% UTF-8. Учебная база знаний, этап 4. Не для клинического применения.
% Медицинские связи имеют assertion_id и источник; веса — учебные оценки автора.
% verified означает сверку положения со страницей, не клиническую валидацию.
% Неполнота справочника не означает отсутствие болезни или безопасность лечения.
:- encoding(utf8).

facts_predicate(source/4).
facts_predicate(source_scope/3).
facts_predicate(disease_group/3).
facts_predicate(group_classification/2).
facts_predicate(pathogen/4).
facts_predicate(disease/3).
facts_predicate(member_of/2).
facts_predicate(knowledge_assertion/3).
facts_predicate(supported_by/3).
facts_predicate(caused_by/3).
facts_predicate(knowledge_limit/2).
facts_predicate(etiology_context/3).
facts_predicate(symptom/4).
facts_predicate(evidence_group/2).
facts_predicate(symptom_parent/2).
facts_predicate(symptom_profile/7).
facts_predicate(weight_basis/3).
facts_predicate(incubation_period/5).
facts_predicate(incubation_note/3).
facts_predicate(test_definition/4).
facts_predicate(test_relevance/6).
facts_predicate(test_analyte/5).
facts_predicate(test_limit/2).
facts_predicate(chronic_condition/2).
facts_predicate(condition_risk/5).
facts_predicate(disease_stage/5).
facts_predicate(stage_coverage/2).
facts_predicate(stage_symptom/3).
facts_predicate(season_profile/5).
facts_predicate(local_seasonality_status/3).
facts_predicate(treatment_reference/4).
facts_predicate(treatment_indication/4).
facts_predicate(contraindication/4).
facts_predicate(treatment_restriction/4).
facts_predicate(restriction_coverage/2).
facts_predicate(symptom_state/1).
facts_predicate(severity_level/1).
facts_predicate(knowledge_version/1).
facts_predicate(weight_policy/3).
facts_predicate(medical_inference_policy/3).

% source/4
source(s01, "Clinical Signs and Symptoms of Influenza", "https://www.cdc.gov/flu/hcp/clinical-signs/index.html", "2026-12-09").
source(s02, "Diagnosis for Flu", "https://www.cdc.gov/flu/testing/", "2026-12-09").
source(s03, "Symptoms of COVID-19", "https://www.cdc.gov/covid/signs-symptoms/", "2026-12-10").
source(s04, "Overview of Testing for SARS-CoV-2", "https://www.cdc.gov/covid/hcp/clinical-care/overview-testing-sars-cov-2.html", "2026-12-09").
source(s05, "Clinical Features of Pertussis", "https://www.cdc.gov/pertussis/hcp/clinical-signs/", "2026-12-09").
source(s06, "Laboratory Testing for Pertussis", "https://www.cdc.gov/pertussis/php/laboratories/", "2026-12-10").
source(s07, "About Whooping Cough", "https://www.cdc.gov/pertussis/about/", "2026-12-09").
source(s08, "Clinical Overview of Measles", "https://www.cdc.gov/measles/hcp/clinical-overview/index.html", "2026-12-09").
source(s09, "Laboratory Testing for Measles", "https://www.cdc.gov/measles/php/laboratories/index.html", "2026-12-09").
source(s10, "Clinical Overview of Rubella", "https://www.cdc.gov/rubella/hcp/clinical-overview/index.html", "2026-12-09").
source(s11, "Serology Testing for Rubella", "https://www.cdc.gov/rubella/php/laboratories/serology-testing.html", "2026-12-09").
source(s12, "Clinical Overview of Chickenpox", "https://www.cdc.gov/chickenpox/hcp/clinical-overview/index.html", "2026-12-09").
source(s13, "Chickenpox Symptoms and Complications", "https://www.cdc.gov/chickenpox/signs-symptoms/index.html", "2026-12-09").
source(s14, "Laboratory Testing for VZV", "https://www.cdc.gov/chickenpox/php/laboratories/index.html", "2026-12-09").
source(s15, "Clinical Guidance for Scarlet Fever", "https://www.cdc.gov/group-a-strep/hcp/clinical-guidance/scarlet-fever.html", "2026-12-09").
source(s16, "Clinical Guidance for Group A Streptococcal Pharyngitis", "https://www.cdc.gov/group-a-strep/hcp/clinical-guidance/strep-throat.html", "2026-12-09").
source(s17, "About Infectious Mononucleosis", "https://www.cdc.gov/epstein-barr/about/mononucleosis.html", "2026-12-09").
source(s18, "Laboratory Testing for EBV", "https://www.cdc.gov/epstein-barr/php/laboratories/index.html", "2026-12-10").
source(s19, "Norovirus", "https://www.cdc.gov/yellow-book/hcp/travel-associated-infections-diseases/norovirus.html", "2026-12-09").
source(s20, "Laboratory Testing for Norovirus", "https://www.cdc.gov/norovirus/php/laboratories/index.html", "2026-12-09").
source(s21, "Clinical Overview of Rotavirus", "https://www.cdc.gov/rotavirus/hcp/clinical-overview/index.html", "2026-12-09").
source(s22, "Clinical Overview of Salmonellosis", "https://www.cdc.gov/salmonella/hcp/clinical-overview/index.html", "2026-12-09").
source(s23, "Clinical Overview of Shigellosis", "https://www.cdc.gov/shigella/hcp/clinical-overview/index.html", "2026-12-09").
source(s24, "About Shigella Infection", "https://www.cdc.gov/shigella/about/index.html", "2026-12-09").
source(s25, "Clinical Overview of Campylobacter", "https://www.cdc.gov/campylobacter/hcp/clinical-overview/index.html", "2026-12-09").
source(s26, "Clinical Screening and Diagnosis for Hepatitis A", "https://www.cdc.gov/hepatitis-a/hcp/diagnosis-testing/index.html", "2026-12-09").
source(s27, "Symptoms of Hepatitis A", "https://www.cdc.gov/hepatitis-a/signs-symptoms/index.html", "2026-12-09").
source(s28, "Rubella", "https://www.who.int/news-room/fact-sheets/detail/rubella", "2026-12-09").
source(s29, "People at Increased Risk for Flu Complications", "https://www.cdc.gov/flu/highrisk/index.htm", "2026-12-09").
source(s30, "Flu Season", "https://www.cdc.gov/flu/about/season.html/", "2026-12-09").
source(s31, "Рубрикатор клинических рекомендаций", "https://cr.minzdrav.gov.ru/", "2026-12-09").
source(s32, "Государственный реестр лекарственных средств", "https://grls.rosminzdrav.ru/Default.aspx", "2026-12-09").
source(s33, "Influenza (seasonal)", "https://www.who.int/news-room/fact-sheets/detail/influenza-%28seasonal%29", "2026-12-09").
source(s34, "Clinical Presentation of COVID-19", "https://www.cdc.gov/covid/hcp/clinical-care/covid19-presentation.html", "2026-12-09").
source(s35, "Clinical Overview of Pertussis", "https://www.cdc.gov/pertussis/hcp/clinical-overview/", "2026-12-09").
source(s36, "Measles Symptoms and Complications", "https://www.cdc.gov/measles/signs-symptoms/index.html", "2026-12-09").
source(s37, "How to Treat Chickenpox", "https://www.cdc.gov/chickenpox/treatment/index.html", "2026-12-09").
source(s38, "Symptoms of Salmonella Infection", "https://www.cdc.gov/salmonella/signs-symptoms/index.html", "2026-12-09").
source(s39, "Signs and Symptoms of Shigella Infection", "https://www.cdc.gov/shigella/signs-symptoms/index.html", "2026-12-09").
source(s40, "Clinical Overview of Hepatitis A", "https://www.cdc.gov/hepatitis-a/hcp/clinical-overview/index.html", "2026-12-09").
source(s41, "About Campylobacter Infection", "https://www.cdc.gov/campylobacter/about/", "2026-12-09").
source(s42, "Norovirus Outbreaks", "https://www.cdc.gov/norovirus/outbreak-basics/", "2026-12-09").
source(s43, "AMOXICILLIN tablet, film coated; label setid ad804b34-169c-44bf-a469-f1149433d96b", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ad804b34-169c-44bf-a469-f1149433d96b", "2026-12-09").
source(s44, "Types of COVID-19 Treatment", "https://www.cdc.gov/covid/treatment/index.html", "2026-12-09").
source(s45, "Treatment of Flu", "https://www.cdc.gov/flu/treatment/index.html", "2026-12-09").
source(s46, "Treatment of Pertussis", "https://www.cdc.gov/pertussis/hcp/clinical-care/index.html", "2026-12-09").
source(s47, "About Rubella", "https://www.cdc.gov/rubella/about/index.html", "2026-12-09").
source(s48, "Treatment of Shigella Infection", "https://www.cdc.gov/shigella/treatment/index.html", "2026-12-09").

% source_scope/3
source_scope(s01, reviewed_page, "CDC").
source_scope(s02, reviewed_page, "CDC").
source_scope(s03, reviewed_page, "CDC").
source_scope(s04, reviewed_page, "CDC").
source_scope(s05, reviewed_page, "CDC").
source_scope(s06, reviewed_page, "CDC").
source_scope(s07, reviewed_page, "CDC").
source_scope(s08, reviewed_page, "CDC").
source_scope(s09, reviewed_page, "CDC").
source_scope(s10, reviewed_page, "CDC").
source_scope(s11, reviewed_page, "CDC").
source_scope(s12, reviewed_page, "CDC").
source_scope(s13, reviewed_page, "CDC").
source_scope(s14, reviewed_page, "CDC").
source_scope(s15, reviewed_page, "CDC").
source_scope(s16, reviewed_page, "CDC").
source_scope(s17, reviewed_page, "CDC").
source_scope(s18, reviewed_page, "CDC").
source_scope(s19, reviewed_page, "CDC Yellow Book").
source_scope(s20, reviewed_page, "CDC").
source_scope(s21, reviewed_page, "CDC").
source_scope(s22, reviewed_page, "CDC").
source_scope(s23, reviewed_page, "CDC").
source_scope(s24, reviewed_page, "CDC").
source_scope(s25, reviewed_page, "CDC").
source_scope(s26, reviewed_page, "CDC").
source_scope(s27, reviewed_page, "CDC").
source_scope(s28, reviewed_page, "WHO").
source_scope(s29, reviewed_page, "CDC").
source_scope(s30, reviewed_page, "CDC").
source_scope(s31, background_directory, "Минздрав России").
source_scope(s32, background_directory, "Минздрав России").
source_scope(s33, reviewed_page, "WHO").
source_scope(s34, reviewed_page, "CDC").
source_scope(s35, reviewed_page, "CDC").
source_scope(s36, reviewed_page, "CDC").
source_scope(s37, reviewed_page, "CDC").
source_scope(s38, reviewed_page, "CDC").
source_scope(s39, reviewed_page, "CDC").
source_scope(s40, reviewed_page, "CDC").
source_scope(s41, reviewed_page, "CDC").
source_scope(s42, reviewed_page, "CDC").
source_scope(s43, reviewed_page, "NLM/DailyMed").
source_scope(s44, reviewed_page, "CDC").
source_scope(s45, reviewed_page, "CDC").
source_scope(s46, reviewed_page, "CDC").
source_scope(s47, reviewed_page, "CDC").
source_scope(s48, reviewed_page, "CDC").

% disease_group/3
disease_group(respiratory, "Респираторные инфекции", unknown).
disease_group(exanthematous, "Инфекции с экзантемой", unknown).
disease_group(pharyngitis_lymphatic, "Инфекции с фарингитом и лимфаденопатией", unknown).
disease_group(intestinal, "Кишечные инфекции", unknown).
disease_group(hepatic, "Инфекции с поражением печени", unknown).

% group_classification/2
group_classification(respiratory, educational_syndrome).
group_classification(exanthematous, educational_syndrome).
group_classification(pharyngitis_lymphatic, educational_syndrome).
group_classification(intestinal, educational_syndrome).
group_classification(hepatic, educational_syndrome).

% pathogen/4
pathogen(influenza_viruses, "Вирусы сезонного гриппа", virus, group).
pathogen(sars_cov_2, "SARS-CoV-2", virus, named_virus).
pathogen(bordetella_pertussis, "Bordetella pertussis", bacterium, species).
pathogen(measles_virus, "Вирус кори", virus, named_virus).
pathogen(rubella_virus, "Вирус краснухи", virus, named_virus).
pathogen(varicella_zoster_virus, "Varicella-zoster virus", virus, named_virus).
pathogen(streptococcus_pyogenes, "Streptococcus pyogenes", bacterium, species).
pathogen(epstein_barr_virus, "Epstein-Barr virus", virus, named_virus).
pathogen(noroviruses, "Норовирусы", virus, group).
pathogen(rotaviruses, "Ротавирусы", virus, group).
pathogen(nontyphoidal_salmonella, "Нетифоидные Salmonella spp.", bacterium, group).
pathogen(shigella_species, "Shigella spp.", bacterium, genus).
pathogen(campylobacter_species, "Campylobacter spp.", bacterium, genus).
pathogen(hepatitis_a_virus, "Вирус гепатита A", virus, named_virus).

% disease/3
disease(influenza, "Сезонный грипп", "Сезонная инфекция; вне рамок — зоонозный грипп").
disease(covid19, "COVID-19", "Острая инфекция SARS-CoV-2").
disease(pertussis, "Коклюш", "Инфекция B. pertussis").
disease(measles, "Корь", "Приобретённая корь").
disease(rubella, "Краснуха", "Приобретённая форма; не врождённый синдром").
disease(varicella, "Ветряная оспа", "Первичная VZV-инфекция; не опоясывающий герпес").
disease(scarlet_fever, "Скарлатина", "В том числе связанная с фарингитом").
disease(gas_pharyngitis, "Стрептококковый фарингит группы A", "Фарингит, связанный с GAS").
disease(ebv_mononucleosis, "EBV-ассоциированный инфекционный мононуклеоз", "Не все причины мононуклеозоподобного синдрома").
disease(norovirus_gastroenteritis, "Норовирусный гастроэнтерит", "Острый гастроэнтерит").
disease(rotavirus_gastroenteritis, "Ротавирусный гастроэнтерит", "Острый гастроэнтерит").
disease(nontyphoidal_salmonellosis, "Нетифоидный сальмонеллёз", "Кишечная форма; не брюшной тиф").
disease(shigellosis, "Шигеллёз", "Кишечная инфекция Shigella spp.").
disease(campylobacteriosis, "Кампилобактериоз", "Кишечная форма").
disease(hepatitis_a, "Острый вирусный гепатит A", "Острая HAV-инфекция").

% member_of/2
member_of(influenza, respiratory).
member_of(covid19, respiratory).
member_of(pertussis, respiratory).
member_of(measles, exanthematous).
member_of(rubella, exanthematous).
member_of(varicella, exanthematous).
member_of(scarlet_fever, exanthematous).
member_of(gas_pharyngitis, pharyngitis_lymphatic).
member_of(ebv_mononucleosis, pharyngitis_lymphatic).
member_of(norovirus_gastroenteritis, intestinal).
member_of(rotavirus_gastroenteritis, intestinal).
member_of(nontyphoidal_salmonellosis, intestinal).
member_of(shigellosis, intestinal).
member_of(campylobacteriosis, intestinal).
member_of(hepatitis_a, hepatic).
member_of(scarlet_fever, pharyngitis_lymphatic).

% knowledge_assertion/3
knowledge_assertion(etiology_influenza, verified, stage4_v1).
knowledge_assertion(etiology_covid19, verified, stage4_v1).
knowledge_assertion(etiology_pertussis, verified, stage4_v1).
knowledge_assertion(etiology_measles, verified, stage4_v1).
knowledge_assertion(etiology_rubella, verified, stage4_v1).
knowledge_assertion(etiology_varicella, verified, stage4_v1).
knowledge_assertion(etiology_scarlet_fever, verified, stage4_v1).
knowledge_assertion(etiology_gas_pharyngitis, verified, stage4_v1).
knowledge_assertion(etiology_ebv_mononucleosis, verified, stage4_v1).
knowledge_assertion(etiology_norovirus_gastroenteritis, verified, stage4_v1).
knowledge_assertion(etiology_rotavirus_gastroenteritis, verified, stage4_v1).
knowledge_assertion(etiology_nontyphoidal_salmonellosis, verified, stage4_v1).
knowledge_assertion(etiology_shigellosis, verified, stage4_v1).
knowledge_assertion(etiology_campylobacteriosis, verified, stage4_v1).
knowledge_assertion(etiology_hepatitis_a, verified, stage4_v1).
knowledge_assertion(sym_influenza_fever, verified, stage4_v1).
knowledge_assertion(sym_influenza_chills, verified, stage4_v1).
knowledge_assertion(sym_influenza_fatigue, verified, stage4_v1).
knowledge_assertion(sym_influenza_headache, verified, stage4_v1).
knowledge_assertion(sym_influenza_myalgia, verified, stage4_v1).
knowledge_assertion(sym_influenza_cough, verified, stage4_v1).
knowledge_assertion(sym_influenza_dry_cough, verified, stage4_v1).
knowledge_assertion(sym_influenza_sore_throat, verified, stage4_v1).
knowledge_assertion(sym_influenza_rhinorrhea, verified, stage4_v1).
knowledge_assertion(sym_covid19_fever, verified, stage4_v1).
knowledge_assertion(sym_covid19_chills, verified, stage4_v1).
knowledge_assertion(sym_covid19_fatigue, verified, stage4_v1).
knowledge_assertion(sym_covid19_headache, verified, stage4_v1).
knowledge_assertion(sym_covid19_myalgia, verified, stage4_v1).
knowledge_assertion(sym_covid19_cough, verified, stage4_v1).
knowledge_assertion(sym_covid19_sore_throat, verified, stage4_v1).
knowledge_assertion(sym_covid19_rhinorrhea, verified, stage4_v1).
knowledge_assertion(sym_covid19_nasal_congestion, verified, stage4_v1).
knowledge_assertion(sym_covid19_smell_loss, verified, stage4_v1).
knowledge_assertion(sym_covid19_taste_loss, verified, stage4_v1).
knowledge_assertion(sym_covid19_dyspnea, verified, stage4_v1).
knowledge_assertion(sym_covid19_nausea, verified, stage4_v1).
knowledge_assertion(sym_covid19_vomiting, verified, stage4_v1).
knowledge_assertion(sym_covid19_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_pertussis_cough, verified, stage4_v1).
knowledge_assertion(sym_pertussis_paroxysmal_cough, verified, stage4_v1).
knowledge_assertion(sym_pertussis_inspiratory_whoop, verified, stage4_v1).
knowledge_assertion(sym_pertussis_posttussive_vomiting, verified, stage4_v1).
knowledge_assertion(sym_pertussis_rhinorrhea, verified, stage4_v1).
knowledge_assertion(sym_measles_fever, verified, stage4_v1).
knowledge_assertion(sym_measles_fatigue, verified, stage4_v1).
knowledge_assertion(sym_measles_cough, verified, stage4_v1).
knowledge_assertion(sym_measles_rhinorrhea, verified, stage4_v1).
knowledge_assertion(sym_measles_conjunctivitis, verified, stage4_v1).
knowledge_assertion(sym_measles_koplik_spots, verified, stage4_v1).
knowledge_assertion(sym_measles_rash, verified, stage4_v1).
knowledge_assertion(sym_measles_maculopapular_rash, verified, stage4_v1).
knowledge_assertion(sym_rubella_fever, verified, stage4_v1).
knowledge_assertion(sym_rubella_rash, verified, stage4_v1).
knowledge_assertion(sym_rubella_maculopapular_rash, verified, stage4_v1).
knowledge_assertion(sym_rubella_postauricular_lymphadenopathy, verified, stage4_v1).
knowledge_assertion(sym_varicella_rash, verified, stage4_v1).
knowledge_assertion(sym_varicella_vesicular_rash, verified, stage4_v1).
knowledge_assertion(sym_varicella_itching, verified, stage4_v1).
knowledge_assertion(sym_scarlet_fever_rash, verified, stage4_v1).
knowledge_assertion(sym_scarlet_fever_sandpaper_rash, verified, stage4_v1).
knowledge_assertion(sym_scarlet_fever_strawberry_tongue, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_fever, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_sore_throat, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_cervical_lymphadenopathy, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_headache, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_abdominal_pain, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_nausea, verified, stage4_v1).
knowledge_assertion(sym_gas_pharyngitis_vomiting, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_fatigue, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_fever, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_sore_throat, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_headache, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_myalgia, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_cervical_lymphadenopathy, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_splenomegaly, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_hepatomegaly, verified, stage4_v1).
knowledge_assertion(sym_ebv_mononucleosis_rash, verified, stage4_v1).
knowledge_assertion(sym_norovirus_gastroenteritis_vomiting, verified, stage4_v1).
knowledge_assertion(sym_norovirus_gastroenteritis_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_norovirus_gastroenteritis_nausea, verified, stage4_v1).
knowledge_assertion(sym_norovirus_gastroenteritis_abdominal_pain, verified, stage4_v1).
knowledge_assertion(sym_norovirus_gastroenteritis_fever, verified, stage4_v1).
knowledge_assertion(sym_rotavirus_gastroenteritis_watery_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_rotavirus_gastroenteritis_vomiting, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_blood_in_stool, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_abdominal_pain, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_fever, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_nausea, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_vomiting, verified, stage4_v1).
knowledge_assertion(sym_nontyphoidal_salmonellosis_headache, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_watery_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_blood_in_stool, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_abdominal_pain, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_tenesmus, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_fever, verified, stage4_v1).
knowledge_assertion(sym_shigellosis_fatigue, verified, stage4_v1).
knowledge_assertion(sym_campylobacteriosis_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_campylobacteriosis_blood_in_stool, verified, stage4_v1).
knowledge_assertion(sym_campylobacteriosis_abdominal_pain, verified, stage4_v1).
knowledge_assertion(sym_campylobacteriosis_fever, verified, stage4_v1).
knowledge_assertion(sym_campylobacteriosis_nausea, verified, stage4_v1).
knowledge_assertion(sym_campylobacteriosis_vomiting, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_fever, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_fatigue, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_appetite_loss, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_nausea, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_vomiting, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_diarrhea, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_abdominal_pain, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_jaundice, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_dark_urine, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_pale_stool, verified, stage4_v1).
knowledge_assertion(sym_hepatitis_a_arthralgia, verified, stage4_v1).
knowledge_assertion(sym_rubella_arthralgia, verified, stage4_v1).
knowledge_assertion(inc_influenza, verified, stage4_v1).
knowledge_assertion(inc_covid19, verified, stage4_v1).
knowledge_assertion(inc_pertussis, verified, stage4_v1).
knowledge_assertion(inc_measles, verified, stage4_v1).
knowledge_assertion(inc_rubella, verified, stage4_v1).
knowledge_assertion(inc_varicella, verified, stage4_v1).
knowledge_assertion(inc_scarlet_fever, verified, stage4_v1).
knowledge_assertion(inc_gas_pharyngitis, verified, stage4_v1).
knowledge_assertion(inc_ebv_mononucleosis, verified, stage4_v1).
knowledge_assertion(inc_norovirus_gastroenteritis, verified, stage4_v1).
knowledge_assertion(inc_rotavirus_gastroenteritis, verified, stage4_v1).
knowledge_assertion(inc_nontyphoidal_salmonellosis, verified, stage4_v1).
knowledge_assertion(inc_shigellosis, verified, stage4_v1).
knowledge_assertion(inc_campylobacteriosis, verified, stage4_v1).
knowledge_assertion(inc_hepatitis_a, verified, stage4_v1).
knowledge_assertion(inc_note_pertussis, verified, stage4_v1).
knowledge_assertion(inc_note_covid19, verified, stage4_v1).
knowledge_assertion(test_influenza_influenza_naat, verified, stage4_v1).
knowledge_assertion(test_covid19_sars_cov2_naat, verified, stage4_v1).
knowledge_assertion(test_covid19_sars_cov2_antigen, verified, stage4_v1).
knowledge_assertion(test_pertussis_pertussis_pcr, verified, stage4_v1).
knowledge_assertion(test_measles_measles_rtpcr, verified, stage4_v1).
knowledge_assertion(test_measles_measles_igm, verified, stage4_v1).
knowledge_assertion(test_rubella_rubella_igm, verified, stage4_v1).
knowledge_assertion(test_varicella_vzv_pcr, verified, stage4_v1).
knowledge_assertion(test_gas_pharyngitis_gas_radt, verified, stage4_v1).
knowledge_assertion(test_gas_pharyngitis_gas_throat_culture, verified, stage4_v1).
knowledge_assertion(test_ebv_mononucleosis_ebv_serology_panel, verified, stage4_v1).
knowledge_assertion(test_norovirus_gastroenteritis_stool_viral_pcr_panel, verified, stage4_v1).
knowledge_assertion(test_nontyphoidal_salmonellosis_stool_bacterial_culture, verified, stage4_v1).
knowledge_assertion(test_hepatitis_a_anti_hav_igm, verified, stage4_v1).
knowledge_assertion(test_hepatitis_a_liver_biochemistry_panel, verified, stage4_v1).
knowledge_assertion(test_rota_panel, verified, stage4_v1).
knowledge_assertion(test_shigellosis_culture, verified, stage4_v1).
knowledge_assertion(test_campylobacteriosis_culture, verified, stage4_v1).
knowledge_assertion(test_scarlet_gas_radt, verified, stage4_v1).
knowledge_assertion(test_scarlet_gas_throat_culture, verified, stage4_v1).
knowledge_assertion(risk_flu_asthma, verified, stage4_v1).
knowledge_assertion(risk_flu_copd, verified, stage4_v1).
knowledge_assertion(risk_flu_diabetes, verified, stage4_v1).
knowledge_assertion(risk_flu_chronic_heart_disease, verified, stage4_v1).
knowledge_assertion(risk_flu_chronic_kidney_disease, verified, stage4_v1).
knowledge_assertion(risk_flu_chronic_liver_disease, verified, stage4_v1).
knowledge_assertion(risk_flu_chronic_neurologic_disease, verified, stage4_v1).
knowledge_assertion(risk_flu_chronic_blood_disease, verified, stage4_v1).
knowledge_assertion(risk_flu_hiv_infection, verified, stage4_v1).
knowledge_assertion(risk_flu_malignancy, verified, stage4_v1).
knowledge_assertion(stage_pertussis_catarrhal, verified, stage4_v1).
knowledge_assertion(stage_pertussis_paroxysmal, verified, stage4_v1).
knowledge_assertion(stage_pertussis_convalescent, verified, stage4_v1).
knowledge_assertion(stage_measles_prodrome, verified, stage4_v1).
knowledge_assertion(stage_measles_rash, verified, stage4_v1).
knowledge_assertion(stage_sym_pertussis_catarrhal_rhinorrhea, verified, stage4_v1).
knowledge_assertion(stage_sym_pertussis_paroxysmal_paroxysmal_cough, verified, stage4_v1).
knowledge_assertion(stage_sym_pertussis_paroxysmal_inspiratory_whoop, verified, stage4_v1).
knowledge_assertion(stage_sym_pertussis_paroxysmal_posttussive_vomiting, verified, stage4_v1).
knowledge_assertion(stage_sym_measles_prodrome_fever, verified, stage4_v1).
knowledge_assertion(stage_sym_measles_prodrome_cough, verified, stage4_v1).
knowledge_assertion(stage_sym_measles_prodrome_rhinorrhea, verified, stage4_v1).
knowledge_assertion(stage_sym_measles_prodrome_conjunctivitis, verified, stage4_v1).
knowledge_assertion(stage_sym_measles_rash_maculopapular_rash, verified, stage4_v1).
knowledge_assertion(season_influenza, verified, stage4_v1).
knowledge_assertion(season_rubella, verified, stage4_v1).
knowledge_assertion(season_rotavirus_gastroenteritis, verified, stage4_v1).
knowledge_assertion(season_norovirus_gastroenteritis, verified, stage4_v1).
knowledge_assertion(season_campylobacteriosis, verified, stage4_v1).
knowledge_assertion(treat_influenza_influenza_antivirals, verified, stage4_v1).
knowledge_assertion(treat_covid19_covid_antivirals, verified, stage4_v1).
knowledge_assertion(treat_pertussis_pertussis_antibiotics, verified, stage4_v1).
knowledge_assertion(treat_measles_supportive_care, verified, stage4_v1).
knowledge_assertion(treat_rubella_supportive_care, verified, stage4_v1).
knowledge_assertion(treat_varicella_supportive_care, verified, stage4_v1).
knowledge_assertion(treat_scarlet_fever_gas_antibiotics, verified, stage4_v1).
knowledge_assertion(treat_gas_pharyngitis_gas_antibiotics, verified, stage4_v1).
knowledge_assertion(treat_gas_pharyngitis_amoxicillin_reference, verified, stage4_v1).
knowledge_assertion(treat_ebv_mononucleosis_supportive_care, verified, stage4_v1).
knowledge_assertion(treat_norovirus_gastroenteritis_rehydration, verified, stage4_v1).
knowledge_assertion(treat_rotavirus_gastroenteritis_rehydration, verified, stage4_v1).
knowledge_assertion(treat_nontyphoidal_salmonellosis_rehydration, verified, stage4_v1).
knowledge_assertion(treat_shigellosis_rehydration, verified, stage4_v1).
knowledge_assertion(treat_campylobacteriosis_rehydration, verified, stage4_v1).
knowledge_assertion(treat_hepatitis_a_supportive_care, verified, stage4_v1).
knowledge_assertion(restriction_amoxicillin_serious_beta_lactam_hypersensitivity, verified, stage4_v1).
knowledge_assertion(restriction_amoxicillin_mono_warning, verified, stage4_v1).
knowledge_assertion(restriction_ampicillin_mono_warning, verified, stage4_v1).
knowledge_assertion(restriction_aspirin_child_varicella, verified, stage4_v1).
knowledge_assertion(restriction_loperamide_bloody_diarrhea, verified, stage4_v1).

knowledge_assertion(emergency_dyspnea, verified, stage5_v1).
knowledge_assertion(ebv_recent_pattern, verified, stage5_v1).
knowledge_assertion(pertussis_pcr_timing, verified, stage5_v1).

% supported_by/3
supported_by(etiology_influenza, s01, "Cause / Introduction / Overview").
supported_by(etiology_covid19, s03, "Cause / Introduction / Overview").
supported_by(etiology_pertussis, s07, "Cause / Introduction / Overview").
supported_by(etiology_measles, s08, "Cause / Introduction / Overview").
supported_by(etiology_rubella, s10, "Cause / Introduction / Overview").
supported_by(etiology_varicella, s12, "Cause / Introduction / Overview").
supported_by(etiology_scarlet_fever, s15, "Cause / Introduction / Overview").
supported_by(etiology_gas_pharyngitis, s16, "Cause / Introduction / Overview").
supported_by(etiology_ebv_mononucleosis, s17, "Cause / Introduction / Overview").
supported_by(etiology_norovirus_gastroenteritis, s19, "Cause / Introduction / Overview").
supported_by(etiology_rotavirus_gastroenteritis, s21, "Cause / Introduction / Overview").
supported_by(etiology_nontyphoidal_salmonellosis, s22, "Cause / Introduction / Overview").
supported_by(etiology_shigellosis, s23, "Cause / Introduction / Overview").
supported_by(etiology_campylobacteriosis, s25, "Cause / Introduction / Overview").
supported_by(etiology_hepatitis_a, s40, "Cause / Introduction / Overview").
supported_by(sym_influenza_fever, s01, "Uncomplicated influenza").
supported_by(sym_influenza_chills, s01, "Uncomplicated influenza").
supported_by(sym_influenza_fatigue, s01, "Uncomplicated influenza").
supported_by(sym_influenza_headache, s01, "Uncomplicated influenza").
supported_by(sym_influenza_myalgia, s01, "Uncomplicated influenza").
supported_by(sym_influenza_cough, s01, "Uncomplicated influenza").
supported_by(sym_influenza_dry_cough, s01, "Uncomplicated influenza").
supported_by(sym_influenza_sore_throat, s01, "Uncomplicated influenza").
supported_by(sym_influenza_rhinorrhea, s01, "Uncomplicated influenza").
supported_by(sym_covid19_fever, s03, "Signs and Symptoms").
supported_by(sym_covid19_chills, s03, "Signs and Symptoms").
supported_by(sym_covid19_fatigue, s03, "Signs and Symptoms").
supported_by(sym_covid19_headache, s03, "Signs and Symptoms").
supported_by(sym_covid19_myalgia, s03, "Signs and Symptoms").
supported_by(sym_covid19_cough, s03, "Signs and Symptoms").
supported_by(sym_covid19_sore_throat, s03, "Signs and Symptoms").
supported_by(sym_covid19_rhinorrhea, s03, "Signs and Symptoms").
supported_by(sym_covid19_nasal_congestion, s03, "Signs and Symptoms").
supported_by(sym_covid19_smell_loss, s03, "Signs and Symptoms").
supported_by(sym_covid19_taste_loss, s03, "Signs and Symptoms").
supported_by(sym_covid19_dyspnea, s03, "Signs and Symptoms").
supported_by(sym_covid19_nausea, s03, "Signs and Symptoms").
supported_by(sym_covid19_vomiting, s03, "Signs and Symptoms").
supported_by(sym_covid19_diarrhea, s03, "Signs and Symptoms").
supported_by(sym_pertussis_cough, s05, "Clinical stages / paroxysmal").
supported_by(sym_pertussis_paroxysmal_cough, s05, "Clinical stages / paroxysmal").
supported_by(sym_pertussis_inspiratory_whoop, s05, "Clinical stages / paroxysmal").
supported_by(sym_pertussis_posttussive_vomiting, s05, "Clinical stages / paroxysmal").
supported_by(sym_pertussis_rhinorrhea, s05, "Clinical stages / paroxysmal").
supported_by(sym_measles_fever, s08, "Clinical features").
supported_by(sym_measles_fatigue, s08, "Clinical features").
supported_by(sym_measles_cough, s08, "Clinical features").
supported_by(sym_measles_rhinorrhea, s08, "Clinical features").
supported_by(sym_measles_conjunctivitis, s08, "Clinical features").
supported_by(sym_measles_koplik_spots, s08, "Clinical features").
supported_by(sym_measles_rash, s08, "Clinical features").
supported_by(sym_measles_maculopapular_rash, s08, "Clinical features").
supported_by(sym_rubella_fever, s10, "Clinical features").
supported_by(sym_rubella_rash, s10, "Clinical features").
supported_by(sym_rubella_maculopapular_rash, s10, "Clinical features").
supported_by(sym_rubella_postauricular_lymphadenopathy, s10, "Clinical features").
supported_by(sym_varicella_rash, s13, "Signs and symptoms").
supported_by(sym_varicella_vesicular_rash, s13, "Signs and symptoms").
supported_by(sym_varicella_itching, s13, "Signs and symptoms").
supported_by(sym_scarlet_fever_rash, s15, "Clinical features").
supported_by(sym_scarlet_fever_sandpaper_rash, s15, "Clinical features").
supported_by(sym_scarlet_fever_strawberry_tongue, s15, "Clinical features").
supported_by(sym_gas_pharyngitis_fever, s16, "Clinical features").
supported_by(sym_gas_pharyngitis_sore_throat, s16, "Clinical features").
supported_by(sym_gas_pharyngitis_cervical_lymphadenopathy, s16, "Clinical features").
supported_by(sym_gas_pharyngitis_headache, s16, "Clinical features").
supported_by(sym_gas_pharyngitis_abdominal_pain, s16, "Clinical features").
supported_by(sym_gas_pharyngitis_nausea, s16, "Clinical features").
supported_by(sym_gas_pharyngitis_vomiting, s16, "Clinical features").
supported_by(sym_ebv_mononucleosis_fatigue, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_fever, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_sore_throat, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_headache, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_myalgia, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_cervical_lymphadenopathy, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_splenomegaly, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_hepatomegaly, s17, "Signs and symptoms").
supported_by(sym_ebv_mononucleosis_rash, s17, "Signs and symptoms").
supported_by(sym_norovirus_gastroenteritis_vomiting, s19, "Clinical presentation").
supported_by(sym_norovirus_gastroenteritis_diarrhea, s19, "Clinical presentation").
supported_by(sym_norovirus_gastroenteritis_nausea, s19, "Clinical presentation").
supported_by(sym_norovirus_gastroenteritis_abdominal_pain, s19, "Clinical presentation").
supported_by(sym_norovirus_gastroenteritis_fever, s19, "Clinical presentation").
supported_by(sym_rotavirus_gastroenteritis_watery_diarrhea, s21, "Clinical features").
supported_by(sym_rotavirus_gastroenteritis_vomiting, s21, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_diarrhea, s22, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_blood_in_stool, s22, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_abdominal_pain, s22, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_fever, s22, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_nausea, s22, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_vomiting, s22, "Clinical features").
supported_by(sym_nontyphoidal_salmonellosis_headache, s22, "Clinical features").
supported_by(sym_shigellosis_diarrhea, s23, "Clinical features").
supported_by(sym_shigellosis_watery_diarrhea, s23, "Clinical features").
supported_by(sym_shigellosis_blood_in_stool, s23, "Clinical features").
supported_by(sym_shigellosis_abdominal_pain, s23, "Clinical features").
supported_by(sym_shigellosis_tenesmus, s23, "Clinical features").
supported_by(sym_shigellosis_fever, s23, "Clinical features").
supported_by(sym_shigellosis_fatigue, s23, "Clinical features").
supported_by(sym_campylobacteriosis_diarrhea, s25, "Clinical features").
supported_by(sym_campylobacteriosis_blood_in_stool, s25, "Clinical features").
supported_by(sym_campylobacteriosis_abdominal_pain, s25, "Clinical features").
supported_by(sym_campylobacteriosis_fever, s25, "Clinical features").
supported_by(sym_campylobacteriosis_nausea, s25, "Clinical features").
supported_by(sym_campylobacteriosis_vomiting, s25, "Clinical features").
supported_by(sym_hepatitis_a_fever, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_fatigue, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_appetite_loss, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_nausea, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_vomiting, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_diarrhea, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_abdominal_pain, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_jaundice, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_dark_urine, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_pale_stool, s27, "Signs and symptoms").
supported_by(sym_hepatitis_a_arthralgia, s27, "Signs and symptoms").
supported_by(sym_rubella_arthralgia, s28, "Symptoms").
supported_by(inc_influenza, s33, "Symptoms").
supported_by(inc_covid19, s34, "Incubation period").
supported_by(inc_pertussis, s35, "Incubation").
supported_by(inc_measles, s36, "7–14 days: first symptoms").
supported_by(inc_rubella, s10, "Incubation period").
supported_by(inc_varicella, s12, "Incubation period").
supported_by(inc_scarlet_fever, s15, "Overview").
supported_by(inc_gas_pharyngitis, s16, "Cause").
supported_by(inc_ebv_mononucleosis, s17, "When you feel sick").
supported_by(inc_norovirus_gastroenteritis, s19, "Clinical presentation").
supported_by(inc_rotavirus_gastroenteritis, s21, "Incubation period").
supported_by(inc_nontyphoidal_salmonellosis, s38, "Signs and symptoms").
supported_by(inc_shigellosis, s39, "Signs and symptoms").
supported_by(inc_campylobacteriosis, s25, "Clinical features").
supported_by(inc_hepatitis_a, s40, "Incubation period").
supported_by(inc_note_pertussis, s35, "Incubation").
supported_by(inc_note_covid19, s34, "Incubation period").
supported_by(test_influenza_influenza_naat, s02, "Testing and diagnosis / laboratory methods").
supported_by(test_covid19_sars_cov2_naat, s04, "Testing and diagnosis / laboratory methods").
supported_by(test_covid19_sars_cov2_antigen, s04, "Testing and diagnosis / laboratory methods").
supported_by(test_pertussis_pertussis_pcr, s06, "Testing and diagnosis / laboratory methods").
supported_by(test_measles_measles_rtpcr, s09, "Testing and diagnosis / laboratory methods").
supported_by(test_measles_measles_igm, s09, "Testing and diagnosis / laboratory methods").
supported_by(test_rubella_rubella_igm, s11, "Testing and diagnosis / laboratory methods").
supported_by(test_varicella_vzv_pcr, s14, "Testing and diagnosis / laboratory methods").
supported_by(test_gas_pharyngitis_gas_radt, s16, "Testing and diagnosis / laboratory methods").
supported_by(test_gas_pharyngitis_gas_throat_culture, s16, "Testing and diagnosis / laboratory methods").
supported_by(test_ebv_mononucleosis_ebv_serology_panel, s18, "Testing and diagnosis / laboratory methods").
supported_by(test_norovirus_gastroenteritis_stool_viral_pcr_panel, s20, "Testing and diagnosis / laboratory methods").
supported_by(test_nontyphoidal_salmonellosis_stool_bacterial_culture, s22, "Testing and diagnosis / laboratory methods").
supported_by(test_hepatitis_a_anti_hav_igm, s26, "Testing and diagnosis / laboratory methods").
supported_by(test_hepatitis_a_liver_biochemistry_panel, s26, "Testing and diagnosis / laboratory methods").
supported_by(test_rota_panel, s21, "Testing and diagnosis").
supported_by(test_shigellosis_culture, s23, "Testing and diagnosis / Diagnosis").
supported_by(test_campylobacteriosis_culture, s25, "Testing and diagnosis / Diagnosis").
supported_by(test_scarlet_gas_radt, s15, "Testing and diagnosis").
supported_by(test_scarlet_gas_throat_culture, s15, "Testing and diagnosis").
supported_by(risk_flu_asthma, s29, "People at increased risk").
supported_by(risk_flu_copd, s29, "People at increased risk").
supported_by(risk_flu_diabetes, s29, "People at increased risk").
supported_by(risk_flu_chronic_heart_disease, s29, "People at increased risk").
supported_by(risk_flu_chronic_kidney_disease, s29, "People at increased risk").
supported_by(risk_flu_chronic_liver_disease, s29, "People at increased risk").
supported_by(risk_flu_chronic_neurologic_disease, s29, "People at increased risk").
supported_by(risk_flu_chronic_blood_disease, s29, "People at increased risk").
supported_by(risk_flu_hiv_infection, s29, "People at increased risk").
supported_by(risk_flu_malignancy, s29, "People at increased risk").
supported_by(stage_pertussis_catarrhal, s05, "Stages to the clinical course").
supported_by(stage_pertussis_paroxysmal, s05, "Stages to the clinical course").
supported_by(stage_pertussis_convalescent, s05, "Stages to the clinical course").
supported_by(stage_measles_prodrome, s08, "Clinical features").
supported_by(stage_measles_rash, s08, "Clinical features").
supported_by(stage_sym_pertussis_catarrhal_rhinorrhea, s05, "Clinical features / stages").
supported_by(stage_sym_pertussis_paroxysmal_paroxysmal_cough, s05, "Clinical features / stages").
supported_by(stage_sym_pertussis_paroxysmal_inspiratory_whoop, s05, "Clinical features / stages").
supported_by(stage_sym_pertussis_paroxysmal_posttussive_vomiting, s05, "Clinical features / stages").
supported_by(stage_sym_measles_prodrome_fever, s08, "Clinical features / stages").
supported_by(stage_sym_measles_prodrome_cough, s08, "Clinical features / stages").
supported_by(stage_sym_measles_prodrome_rhinorrhea, s08, "Clinical features / stages").
supported_by(stage_sym_measles_prodrome_conjunctivitis, s08, "Clinical features / stages").
supported_by(stage_sym_measles_rash_maculopapular_rash, s08, "Clinical features / stages").
supported_by(season_influenza, s30, "Flu season in the United States").
supported_by(season_rubella, s10, "How it spreads").
supported_by(season_rotavirus_gastroenteritis, s21, "Epidemiology").
supported_by(season_norovirus_gastroenteritis, s42, "When outbreaks occur").
supported_by(season_campylobacteriosis, s41, "Overview").
supported_by(treat_influenza_influenza_antivirals, s45, "Treatment / Patient management").
supported_by(treat_covid19_covid_antivirals, s44, "Treatment / Patient management").
supported_by(treat_pertussis_pertussis_antibiotics, s46, "Treatment / Patient management").
supported_by(treat_measles_supportive_care, s08, "Treatment / Patient management").
supported_by(treat_rubella_supportive_care, s47, "Treatment / Patient management").
supported_by(treat_varicella_supportive_care, s37, "Treatment / Patient management").
supported_by(treat_scarlet_fever_gas_antibiotics, s15, "Treatment / Patient management").
supported_by(treat_gas_pharyngitis_gas_antibiotics, s16, "Treatment / Patient management").
supported_by(treat_gas_pharyngitis_amoxicillin_reference, s16, "Treatment / Patient management").
supported_by(treat_ebv_mononucleosis_supportive_care, s17, "Treatment / Patient management").
supported_by(treat_norovirus_gastroenteritis_rehydration, s19, "Treatment / Patient management").
supported_by(treat_rotavirus_gastroenteritis_rehydration, s21, "Treatment / Patient management").
supported_by(treat_nontyphoidal_salmonellosis_rehydration, s22, "Treatment / Patient management").
supported_by(treat_shigellosis_rehydration, s48, "Treatment / Patient management").
supported_by(treat_campylobacteriosis_rehydration, s25, "Treatment / Patient management").
supported_by(treat_hepatitis_a_supportive_care, s40, "Treatment / Patient management").
supported_by(restriction_amoxicillin_serious_beta_lactam_hypersensitivity, s43, "Section 4 CONTRAINDICATIONS").
supported_by(restriction_amoxicillin_mono_warning, s17, "Treatment and recovery / Do not take penicillin antibiotics").
supported_by(restriction_ampicillin_mono_warning, s17, "Treatment and recovery").
supported_by(restriction_aspirin_child_varicella, s37, "Do NOT use aspirin in children with chickenpox").
supported_by(restriction_loperamide_bloody_diarrhea, s48, "Key points").

supported_by(emergency_dyspnea, s03, "When to seek emergency help: trouble breathing").
supported_by(ebv_recent_pattern, s18, "How to interpret tests: Primary infection").
supported_by(pertussis_pcr_timing, s06, "Optimal timing: PCR up to 3 to 4 weeks after cough onset").

% caused_by/3
caused_by(influenza, influenza_viruses, etiology_influenza).
caused_by(covid19, sars_cov_2, etiology_covid19).
caused_by(pertussis, bordetella_pertussis, etiology_pertussis).
caused_by(measles, measles_virus, etiology_measles).
caused_by(rubella, rubella_virus, etiology_rubella).
caused_by(varicella, varicella_zoster_virus, etiology_varicella).
caused_by(scarlet_fever, streptococcus_pyogenes, etiology_scarlet_fever).
caused_by(gas_pharyngitis, streptococcus_pyogenes, etiology_gas_pharyngitis).
caused_by(ebv_mononucleosis, epstein_barr_virus, etiology_ebv_mononucleosis).
caused_by(norovirus_gastroenteritis, noroviruses, etiology_norovirus_gastroenteritis).
caused_by(rotavirus_gastroenteritis, rotaviruses, etiology_rotavirus_gastroenteritis).
caused_by(nontyphoidal_salmonellosis, nontyphoidal_salmonella, etiology_nontyphoidal_salmonellosis).
caused_by(shigellosis, shigella_species, etiology_shigellosis).
caused_by(campylobacteriosis, campylobacter_species, etiology_campylobacteriosis).
caused_by(hepatitis_a, hepatitis_a_virus, etiology_hepatitis_a).

% knowledge_limit/2
knowledge_limit(influenza, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(covid19, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(pertussis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(measles, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(rubella, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(varicella, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(scarlet_fever, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(gas_pharyngitis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(ebv_mononucleosis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(norovirus_gastroenteritis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(rotavirus_gastroenteritis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(nontyphoidal_salmonellosis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(shigellosis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(campylobacteriosis, restricted_catalog_not_exclusion_of_other_diseases).
knowledge_limit(hepatitis_a, restricted_catalog_not_exclusion_of_other_diseases).

% etiology_context/3
etiology_context(scarlet_fever, toxin_producing_strains, etiology_scarlet_fever).

% symptom/4
symptom(fever, "Лихорадка", complaint, reported).
symptom(chills, "Озноб", complaint, reported).
symptom(fatigue, "Утомляемость / слабость", complaint, reported).
symptom(headache, "Головная боль", complaint, reported).
symptom(myalgia, "Мышечные боли", complaint, reported).
symptom(arthralgia, "Боли в суставах", complaint, reported).
symptom(appetite_loss, "Снижение аппетита", complaint, reported).
symptom(nausea, "Тошнота", complaint, reported).
symptom(vomiting, "Рвота", complaint, reported).
symptom(diarrhea, "Диарея", complaint, reported).
symptom(watery_diarrhea, "Водянистая диарея", complaint, reported).
symptom(blood_in_stool, "Видимая кровь в стуле", complaint, reported).
symptom(abdominal_pain, "Боль / спазмы в животе", complaint, reported).
symptom(tenesmus, "Болезненные ложные позывы к дефекации", complaint, reported).
symptom(cough, "Кашель", complaint, reported).
symptom(dry_cough, "Сухой кашель", complaint, reported).
symptom(paroxysmal_cough, "Приступообразный кашель", complaint, reported).
symptom(inspiratory_whoop, "Реприза после приступа кашля", complaint, reported).
symptom(posttussive_vomiting, "Рвота после кашля", complaint, reported).
symptom(sore_throat, "Боль в горле, в том числе при глотании", complaint, reported).
symptom(rhinorrhea, "Насморк", complaint, reported).
symptom(nasal_congestion, "Заложенность носа", complaint, reported).
symptom(smell_loss, "Новая потеря обоняния", complaint, reported).
symptom(taste_loss, "Новая потеря вкуса", complaint, reported).
symptom(dyspnea, "Одышка / затруднение дыхания", complaint, reported).
symptom(conjunctivitis, "Конъюнктивит", clinical_sign, examined).
symptom(rash, "Сыпь", complaint, reported).
symptom(maculopapular_rash, "Пятнисто-папулёзная сыпь", clinical_sign, examined).
symptom(vesicular_rash, "Пузырьковая сыпь", clinical_sign, examined).
symptom(sandpaper_rash, "Шероховатая мелкоточечная сыпь", clinical_sign, examined).
symptom(itching, "Зуд", complaint, reported).
symptom(strawberry_tongue, "«Малиновый язык»", clinical_sign, examined).
symptom(koplik_spots, "Пятна Коплика", clinical_sign, examined).
symptom(cervical_lymphadenopathy, "Увеличение шейных лимфоузлов", clinical_sign, examined).
symptom(postauricular_lymphadenopathy, "Увеличение заушных / подзатылочных лимфоузлов", clinical_sign, examined).
symptom(splenomegaly, "Увеличение селезёнки", clinical_sign, examined).
symptom(hepatomegaly, "Увеличение печени", clinical_sign, examined).
symptom(jaundice, "Желтушность кожи / склер", clinical_sign, examined).
symptom(dark_urine, "Тёмная моча", complaint, reported).
symptom(pale_stool, "Светлый / обесцвеченный стул", complaint, reported).

% evidence_group/2
evidence_group(fever, fever_group).
evidence_group(chills, chills_group).
evidence_group(fatigue, fatigue_group).
evidence_group(headache, headache_group).
evidence_group(myalgia, myalgia_group).
evidence_group(arthralgia, arthralgia_group).
evidence_group(appetite_loss, appetite_loss_group).
evidence_group(nausea, nausea_group).
evidence_group(vomiting, vomiting_group).
evidence_group(diarrhea, stool_group).
evidence_group(watery_diarrhea, stool_group).
evidence_group(blood_in_stool, stool_group).
evidence_group(abdominal_pain, abdominal_pain_group).
evidence_group(tenesmus, stool_group).
evidence_group(cough, cough_group).
evidence_group(dry_cough, cough_group).
evidence_group(paroxysmal_cough, cough_group).
evidence_group(inspiratory_whoop, cough_group).
evidence_group(posttussive_vomiting, vomiting_group).
evidence_group(sore_throat, sore_throat_group).
evidence_group(rhinorrhea, nasal_group).
evidence_group(nasal_congestion, nasal_group).
evidence_group(smell_loss, chemosensory_group).
evidence_group(taste_loss, chemosensory_group).
evidence_group(dyspnea, dyspnea_group).
evidence_group(conjunctivitis, conjunctivitis_group).
evidence_group(rash, rash_group).
evidence_group(maculopapular_rash, rash_group).
evidence_group(vesicular_rash, rash_group).
evidence_group(sandpaper_rash, rash_group).
evidence_group(itching, rash_group).
evidence_group(strawberry_tongue, strawberry_tongue_group).
evidence_group(koplik_spots, koplik_spots_group).
evidence_group(cervical_lymphadenopathy, lymph_group).
evidence_group(postauricular_lymphadenopathy, lymph_group).
evidence_group(splenomegaly, splenomegaly_group).
evidence_group(hepatomegaly, hepatomegaly_group).
evidence_group(jaundice, jaundice_group).
evidence_group(dark_urine, dark_urine_group).
evidence_group(pale_stool, pale_stool_group).

% symptom_parent/2
symptom_parent(dry_cough, cough).
symptom_parent(paroxysmal_cough, cough).
symptom_parent(watery_diarrhea, diarrhea).
symptom_parent(maculopapular_rash, rash).
symptom_parent(vesicular_rash, rash).
symptom_parent(sandpaper_rash, rash).
symptom_parent(posttussive_vomiting, vomiting).

% symptom_profile/7
symptom_profile(profile_influenza_fever, influenza, any_stage, fever, clinical_context_required, 1, sym_influenza_fever).
symptom_profile(profile_influenza_chills, influenza, any_stage, chills, clinical_context_required, 1, sym_influenza_chills).
symptom_profile(profile_influenza_fatigue, influenza, any_stage, fatigue, clinical_context_required, 1, sym_influenza_fatigue).
symptom_profile(profile_influenza_headache, influenza, any_stage, headache, clinical_context_required, 1, sym_influenza_headache).
symptom_profile(profile_influenza_myalgia, influenza, any_stage, myalgia, clinical_context_required, 2, sym_influenza_myalgia).
symptom_profile(profile_influenza_cough, influenza, any_stage, cough, clinical_context_required, 1, sym_influenza_cough).
symptom_profile(profile_influenza_dry_cough, influenza, any_stage, dry_cough, clinical_context_required, 2, sym_influenza_dry_cough).
symptom_profile(profile_influenza_sore_throat, influenza, any_stage, sore_throat, clinical_context_required, 1, sym_influenza_sore_throat).
symptom_profile(profile_influenza_rhinorrhea, influenza, any_stage, rhinorrhea, clinical_context_required, 1, sym_influenza_rhinorrhea).
symptom_profile(profile_covid19_fever, covid19, any_stage, fever, clinical_context_required, 1, sym_covid19_fever).
symptom_profile(profile_covid19_chills, covid19, any_stage, chills, clinical_context_required, 1, sym_covid19_chills).
symptom_profile(profile_covid19_fatigue, covid19, any_stage, fatigue, clinical_context_required, 1, sym_covid19_fatigue).
symptom_profile(profile_covid19_headache, covid19, any_stage, headache, clinical_context_required, 1, sym_covid19_headache).
symptom_profile(profile_covid19_myalgia, covid19, any_stage, myalgia, clinical_context_required, 1, sym_covid19_myalgia).
symptom_profile(profile_covid19_cough, covid19, any_stage, cough, clinical_context_required, 1, sym_covid19_cough).
symptom_profile(profile_covid19_sore_throat, covid19, any_stage, sore_throat, clinical_context_required, 1, sym_covid19_sore_throat).
symptom_profile(profile_covid19_rhinorrhea, covid19, any_stage, rhinorrhea, clinical_context_required, 1, sym_covid19_rhinorrhea).
symptom_profile(profile_covid19_nasal_congestion, covid19, any_stage, nasal_congestion, clinical_context_required, 1, sym_covid19_nasal_congestion).
symptom_profile(profile_covid19_smell_loss, covid19, any_stage, smell_loss, clinical_context_required, 2, sym_covid19_smell_loss).
symptom_profile(profile_covid19_taste_loss, covid19, any_stage, taste_loss, clinical_context_required, 2, sym_covid19_taste_loss).
symptom_profile(profile_covid19_dyspnea, covid19, any_stage, dyspnea, clinical_context_required, 2, sym_covid19_dyspnea).
symptom_profile(profile_covid19_nausea, covid19, any_stage, nausea, clinical_context_required, 1, sym_covid19_nausea).
symptom_profile(profile_covid19_vomiting, covid19, any_stage, vomiting, clinical_context_required, 1, sym_covid19_vomiting).
symptom_profile(profile_covid19_diarrhea, covid19, any_stage, diarrhea, clinical_context_required, 1, sym_covid19_diarrhea).
symptom_profile(profile_pertussis_cough, pertussis, any_stage, cough, clinical_context_required, 1, sym_pertussis_cough).
symptom_profile(profile_pertussis_paroxysmal_cough, pertussis, any_stage, paroxysmal_cough, clinical_context_required, 3, sym_pertussis_paroxysmal_cough).
symptom_profile(profile_pertussis_inspiratory_whoop, pertussis, any_stage, inspiratory_whoop, clinical_context_required, 3, sym_pertussis_inspiratory_whoop).
symptom_profile(profile_pertussis_posttussive_vomiting, pertussis, any_stage, posttussive_vomiting, clinical_context_required, 2, sym_pertussis_posttussive_vomiting).
symptom_profile(profile_pertussis_rhinorrhea, pertussis, any_stage, rhinorrhea, clinical_context_required, 1, sym_pertussis_rhinorrhea).
symptom_profile(profile_measles_fever, measles, any_stage, fever, clinical_context_required, 1, sym_measles_fever).
symptom_profile(profile_measles_fatigue, measles, any_stage, fatigue, clinical_context_required, 1, sym_measles_fatigue).
symptom_profile(profile_measles_cough, measles, any_stage, cough, clinical_context_required, 1, sym_measles_cough).
symptom_profile(profile_measles_rhinorrhea, measles, any_stage, rhinorrhea, clinical_context_required, 1, sym_measles_rhinorrhea).
symptom_profile(profile_measles_conjunctivitis, measles, any_stage, conjunctivitis, clinical_context_required, 2, sym_measles_conjunctivitis).
symptom_profile(profile_measles_koplik_spots, measles, any_stage, koplik_spots, clinical_context_required, 3, sym_measles_koplik_spots).
symptom_profile(profile_measles_rash, measles, any_stage, rash, clinical_context_required, 1, sym_measles_rash).
symptom_profile(profile_measles_maculopapular_rash, measles, any_stage, maculopapular_rash, clinical_context_required, 2, sym_measles_maculopapular_rash).
symptom_profile(profile_rubella_fever, rubella, any_stage, fever, clinical_context_required, 1, sym_rubella_fever).
symptom_profile(profile_rubella_rash, rubella, any_stage, rash, clinical_context_required, 1, sym_rubella_rash).
symptom_profile(profile_rubella_maculopapular_rash, rubella, any_stage, maculopapular_rash, clinical_context_required, 2, sym_rubella_maculopapular_rash).
symptom_profile(profile_rubella_postauricular_lymphadenopathy, rubella, any_stage, postauricular_lymphadenopathy, clinical_context_required, 3, sym_rubella_postauricular_lymphadenopathy).
symptom_profile(profile_varicella_rash, varicella, any_stage, rash, clinical_context_required, 1, sym_varicella_rash).
symptom_profile(profile_varicella_vesicular_rash, varicella, any_stage, vesicular_rash, clinical_context_required, 3, sym_varicella_vesicular_rash).
symptom_profile(profile_varicella_itching, varicella, any_stage, itching, clinical_context_required, 2, sym_varicella_itching).
symptom_profile(profile_scarlet_fever_rash, scarlet_fever, any_stage, rash, clinical_context_required, 1, sym_scarlet_fever_rash).
symptom_profile(profile_scarlet_fever_sandpaper_rash, scarlet_fever, any_stage, sandpaper_rash, clinical_context_required, 3, sym_scarlet_fever_sandpaper_rash).
symptom_profile(profile_scarlet_fever_strawberry_tongue, scarlet_fever, any_stage, strawberry_tongue, clinical_context_required, 2, sym_scarlet_fever_strawberry_tongue).
symptom_profile(profile_gas_pharyngitis_fever, gas_pharyngitis, any_stage, fever, clinical_context_required, 1, sym_gas_pharyngitis_fever).
symptom_profile(profile_gas_pharyngitis_sore_throat, gas_pharyngitis, any_stage, sore_throat, clinical_context_required, 2, sym_gas_pharyngitis_sore_throat).
symptom_profile(profile_gas_pharyngitis_cervical_lymphadenopathy, gas_pharyngitis, any_stage, cervical_lymphadenopathy, clinical_context_required, 2, sym_gas_pharyngitis_cervical_lymphadenopathy).
symptom_profile(profile_gas_pharyngitis_headache, gas_pharyngitis, any_stage, headache, clinical_context_required, 1, sym_gas_pharyngitis_headache).
symptom_profile(profile_gas_pharyngitis_abdominal_pain, gas_pharyngitis, any_stage, abdominal_pain, clinical_context_required, 1, sym_gas_pharyngitis_abdominal_pain).
symptom_profile(profile_gas_pharyngitis_nausea, gas_pharyngitis, any_stage, nausea, clinical_context_required, 1, sym_gas_pharyngitis_nausea).
symptom_profile(profile_gas_pharyngitis_vomiting, gas_pharyngitis, any_stage, vomiting, clinical_context_required, 1, sym_gas_pharyngitis_vomiting).
symptom_profile(profile_ebv_mononucleosis_fatigue, ebv_mononucleosis, any_stage, fatigue, clinical_context_required, 2, sym_ebv_mononucleosis_fatigue).
symptom_profile(profile_ebv_mononucleosis_fever, ebv_mononucleosis, any_stage, fever, clinical_context_required, 1, sym_ebv_mononucleosis_fever).
symptom_profile(profile_ebv_mononucleosis_sore_throat, ebv_mononucleosis, any_stage, sore_throat, clinical_context_required, 2, sym_ebv_mononucleosis_sore_throat).
symptom_profile(profile_ebv_mononucleosis_headache, ebv_mononucleosis, any_stage, headache, clinical_context_required, 1, sym_ebv_mononucleosis_headache).
symptom_profile(profile_ebv_mononucleosis_myalgia, ebv_mononucleosis, any_stage, myalgia, clinical_context_required, 1, sym_ebv_mononucleosis_myalgia).
symptom_profile(profile_ebv_mononucleosis_cervical_lymphadenopathy, ebv_mononucleosis, any_stage, cervical_lymphadenopathy, clinical_context_required, 2, sym_ebv_mononucleosis_cervical_lymphadenopathy).
symptom_profile(profile_ebv_mononucleosis_splenomegaly, ebv_mononucleosis, any_stage, splenomegaly, clinical_context_required, 2, sym_ebv_mononucleosis_splenomegaly).
symptom_profile(profile_ebv_mononucleosis_hepatomegaly, ebv_mononucleosis, any_stage, hepatomegaly, clinical_context_required, 2, sym_ebv_mononucleosis_hepatomegaly).
symptom_profile(profile_ebv_mononucleosis_rash, ebv_mononucleosis, any_stage, rash, clinical_context_required, 1, sym_ebv_mononucleosis_rash).
symptom_profile(profile_norovirus_gastroenteritis_vomiting, norovirus_gastroenteritis, any_stage, vomiting, clinical_context_required, 2, sym_norovirus_gastroenteritis_vomiting).
symptom_profile(profile_norovirus_gastroenteritis_diarrhea, norovirus_gastroenteritis, any_stage, diarrhea, clinical_context_required, 1, sym_norovirus_gastroenteritis_diarrhea).
symptom_profile(profile_norovirus_gastroenteritis_nausea, norovirus_gastroenteritis, any_stage, nausea, clinical_context_required, 1, sym_norovirus_gastroenteritis_nausea).
symptom_profile(profile_norovirus_gastroenteritis_abdominal_pain, norovirus_gastroenteritis, any_stage, abdominal_pain, clinical_context_required, 1, sym_norovirus_gastroenteritis_abdominal_pain).
symptom_profile(profile_norovirus_gastroenteritis_fever, norovirus_gastroenteritis, any_stage, fever, clinical_context_required, 1, sym_norovirus_gastroenteritis_fever).
symptom_profile(profile_rotavirus_gastroenteritis_watery_diarrhea, rotavirus_gastroenteritis, any_stage, watery_diarrhea, clinical_context_required, 2, sym_rotavirus_gastroenteritis_watery_diarrhea).
symptom_profile(profile_rotavirus_gastroenteritis_vomiting, rotavirus_gastroenteritis, any_stage, vomiting, clinical_context_required, 2, sym_rotavirus_gastroenteritis_vomiting).
symptom_profile(profile_nontyphoidal_salmonellosis_diarrhea, nontyphoidal_salmonellosis, any_stage, diarrhea, clinical_context_required, 1, sym_nontyphoidal_salmonellosis_diarrhea).
symptom_profile(profile_nontyphoidal_salmonellosis_blood_in_stool, nontyphoidal_salmonellosis, any_stage, blood_in_stool, clinical_context_required, 2, sym_nontyphoidal_salmonellosis_blood_in_stool).
symptom_profile(profile_nontyphoidal_salmonellosis_abdominal_pain, nontyphoidal_salmonellosis, any_stage, abdominal_pain, clinical_context_required, 1, sym_nontyphoidal_salmonellosis_abdominal_pain).
symptom_profile(profile_nontyphoidal_salmonellosis_fever, nontyphoidal_salmonellosis, any_stage, fever, clinical_context_required, 1, sym_nontyphoidal_salmonellosis_fever).
symptom_profile(profile_nontyphoidal_salmonellosis_nausea, nontyphoidal_salmonellosis, any_stage, nausea, clinical_context_required, 1, sym_nontyphoidal_salmonellosis_nausea).
symptom_profile(profile_nontyphoidal_salmonellosis_vomiting, nontyphoidal_salmonellosis, any_stage, vomiting, clinical_context_required, 1, sym_nontyphoidal_salmonellosis_vomiting).
symptom_profile(profile_nontyphoidal_salmonellosis_headache, nontyphoidal_salmonellosis, any_stage, headache, clinical_context_required, 1, sym_nontyphoidal_salmonellosis_headache).
symptom_profile(profile_shigellosis_diarrhea, shigellosis, any_stage, diarrhea, clinical_context_required, 1, sym_shigellosis_diarrhea).
symptom_profile(profile_shigellosis_watery_diarrhea, shigellosis, any_stage, watery_diarrhea, clinical_context_required, 1, sym_shigellosis_watery_diarrhea).
symptom_profile(profile_shigellosis_blood_in_stool, shigellosis, any_stage, blood_in_stool, clinical_context_required, 2, sym_shigellosis_blood_in_stool).
symptom_profile(profile_shigellosis_abdominal_pain, shigellosis, any_stage, abdominal_pain, clinical_context_required, 1, sym_shigellosis_abdominal_pain).
symptom_profile(profile_shigellosis_tenesmus, shigellosis, any_stage, tenesmus, clinical_context_required, 3, sym_shigellosis_tenesmus).
symptom_profile(profile_shigellosis_fever, shigellosis, any_stage, fever, clinical_context_required, 1, sym_shigellosis_fever).
symptom_profile(profile_shigellosis_fatigue, shigellosis, any_stage, fatigue, clinical_context_required, 1, sym_shigellosis_fatigue).
symptom_profile(profile_campylobacteriosis_diarrhea, campylobacteriosis, any_stage, diarrhea, clinical_context_required, 1, sym_campylobacteriosis_diarrhea).
symptom_profile(profile_campylobacteriosis_blood_in_stool, campylobacteriosis, any_stage, blood_in_stool, clinical_context_required, 2, sym_campylobacteriosis_blood_in_stool).
symptom_profile(profile_campylobacteriosis_abdominal_pain, campylobacteriosis, any_stage, abdominal_pain, clinical_context_required, 1, sym_campylobacteriosis_abdominal_pain).
symptom_profile(profile_campylobacteriosis_fever, campylobacteriosis, any_stage, fever, clinical_context_required, 1, sym_campylobacteriosis_fever).
symptom_profile(profile_campylobacteriosis_nausea, campylobacteriosis, any_stage, nausea, clinical_context_required, 1, sym_campylobacteriosis_nausea).
symptom_profile(profile_campylobacteriosis_vomiting, campylobacteriosis, any_stage, vomiting, clinical_context_required, 1, sym_campylobacteriosis_vomiting).
symptom_profile(profile_hepatitis_a_fever, hepatitis_a, any_stage, fever, clinical_context_required, 1, sym_hepatitis_a_fever).
symptom_profile(profile_hepatitis_a_fatigue, hepatitis_a, any_stage, fatigue, clinical_context_required, 1, sym_hepatitis_a_fatigue).
symptom_profile(profile_hepatitis_a_appetite_loss, hepatitis_a, any_stage, appetite_loss, clinical_context_required, 1, sym_hepatitis_a_appetite_loss).
symptom_profile(profile_hepatitis_a_nausea, hepatitis_a, any_stage, nausea, clinical_context_required, 1, sym_hepatitis_a_nausea).
symptom_profile(profile_hepatitis_a_vomiting, hepatitis_a, any_stage, vomiting, clinical_context_required, 1, sym_hepatitis_a_vomiting).
symptom_profile(profile_hepatitis_a_diarrhea, hepatitis_a, any_stage, diarrhea, clinical_context_required, 1, sym_hepatitis_a_diarrhea).
symptom_profile(profile_hepatitis_a_abdominal_pain, hepatitis_a, any_stage, abdominal_pain, clinical_context_required, 1, sym_hepatitis_a_abdominal_pain).
symptom_profile(profile_hepatitis_a_jaundice, hepatitis_a, any_stage, jaundice, clinical_context_required, 2, sym_hepatitis_a_jaundice).
symptom_profile(profile_hepatitis_a_dark_urine, hepatitis_a, any_stage, dark_urine, clinical_context_required, 2, sym_hepatitis_a_dark_urine).
symptom_profile(profile_hepatitis_a_pale_stool, hepatitis_a, any_stage, pale_stool, clinical_context_required, 2, sym_hepatitis_a_pale_stool).
symptom_profile(profile_hepatitis_a_arthralgia, hepatitis_a, any_stage, arthralgia, clinical_context_required, 1, sym_hepatitis_a_arthralgia).
symptom_profile(profile_rubella_arthralgia, rubella, any_stage, arthralgia, adults_especially_women, 1, sym_rubella_arthralgia).

% weight_basis/3
weight_basis(profile_influenza_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_chills, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_fatigue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_headache, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_myalgia, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_cough, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_dry_cough, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_sore_throat, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_influenza_rhinorrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_chills, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_fatigue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_headache, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_myalgia, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_cough, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_sore_throat, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_rhinorrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_nasal_congestion, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_smell_loss, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_taste_loss, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_dyspnea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_nausea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_covid19_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_pertussis_cough, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_pertussis_paroxysmal_cough, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_pertussis_inspiratory_whoop, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_pertussis_posttussive_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_pertussis_rhinorrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_fatigue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_cough, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_rhinorrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_conjunctivitis, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_koplik_spots, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_measles_maculopapular_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rubella_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rubella_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rubella_maculopapular_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rubella_postauricular_lymphadenopathy, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_varicella_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_varicella_vesicular_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_varicella_itching, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_scarlet_fever_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_scarlet_fever_sandpaper_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_scarlet_fever_strawberry_tongue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_sore_throat, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_cervical_lymphadenopathy, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_headache, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_abdominal_pain, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_nausea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_gas_pharyngitis_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_fatigue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_sore_throat, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_headache, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_myalgia, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_cervical_lymphadenopathy, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_splenomegaly, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_hepatomegaly, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_ebv_mononucleosis_rash, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_norovirus_gastroenteritis_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_norovirus_gastroenteritis_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_norovirus_gastroenteritis_nausea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_norovirus_gastroenteritis_abdominal_pain, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_norovirus_gastroenteritis_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rotavirus_gastroenteritis_watery_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rotavirus_gastroenteritis_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_blood_in_stool, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_abdominal_pain, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_nausea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_nontyphoidal_salmonellosis_headache, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_watery_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_blood_in_stool, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_abdominal_pain, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_tenesmus, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_shigellosis_fatigue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_campylobacteriosis_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_campylobacteriosis_blood_in_stool, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_campylobacteriosis_abdominal_pain, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_campylobacteriosis_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_campylobacteriosis_nausea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_campylobacteriosis_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_fever, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_fatigue, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_appetite_loss, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_nausea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_vomiting, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_diarrhea, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_abdominal_pain, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_jaundice, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_dark_urine, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_pale_stool, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_hepatitis_a_arthralgia, educational_expert_estimate, stage4_weight_policy_v1).
weight_basis(profile_rubella_arthralgia, educational_expert_estimate, stage4_weight_policy_v1).

% incubation_period/5
incubation_period(influenza, hours(24, 96), reported_range, first_symptoms, inc_influenza).
incubation_period(covid19, hours(72, 96), reported_median_interval, first_symptoms_omicron_studies, inc_covid19).
incubation_period(pertussis, hours(120, 240), typical_interval, first_symptoms, inc_pertussis).
incubation_period(measles, hours(168, 336), typical_interval, first_symptoms_not_rash, inc_measles).
incubation_period(rubella, hours(288, 552), reported_range, first_symptoms, inc_rubella).
incubation_period(varicella, hours(240, 504), reported_range, clinical_illness, inc_varicella).
incubation_period(scarlet_fever, hours(48, 120), approximate_interval, clinical_illness, inc_scarlet_fever).
incubation_period(gas_pharyngitis, hours(48, 120), approximate_interval, clinical_illness, inc_gas_pharyngitis).
incubation_period(ebv_mononucleosis, hours(672, 1008), typical_interval, first_symptoms, inc_ebv_mononucleosis).
incubation_period(norovirus_gastroenteritis, hours(12, 48), reported_range, first_symptoms, inc_norovirus_gastroenteritis).
incubation_period(rotavirus_gastroenteritis, hours(48, 48), approximate_point, clinical_illness, inc_rotavirus_gastroenteritis).
incubation_period(nontyphoidal_salmonellosis, hours(6, 144), typical_interval, first_symptoms, inc_nontyphoidal_salmonellosis).
incubation_period(shigellosis, hours(24, 48), typical_interval, first_symptoms, inc_shigellosis).
incubation_period(campylobacteriosis, hours(48, 120), typical_interval, clinical_illness, inc_campylobacteriosis).
incubation_period(hepatitis_a, hours(360, 1200), reported_range, clinical_illness, inc_hepatitis_a).

% incubation_note/3
incubation_note(pertussis, "Симптомы иногда появляются лишь к 21-му дню; типичный интервал не является верхней границей.", inc_note_pertussis).
incubation_note(covid19, "Медианная оценка из исследований периода Omicron, не диапазон для всех вариантов и пациентов.", inc_note_covid19).
incubation_note(rotavirus_gastroenteritis, "Приблизительно 2 дня; запись 48–48 часов не означает точное время у каждого пациента.", inc_rotavirus_gastroenteritis).

% test_definition/4
test_definition(influenza_naat, "Молекулярное исследование на грипп", naat, [respiratory_swab]).
test_definition(sars_cov2_naat, "NAAT на SARS-CoV-2", naat, [respiratory_swab]).
test_definition(sars_cov2_antigen, "Антиген SARS-CoV-2", antigen, [respiratory_swab]).
test_definition(pertussis_pcr, "PCR на B. pertussis", pcr, [nasopharyngeal_swab]).
test_definition(measles_rtpcr, "RT-PCR на вирус кори", rt_pcr, [throat_swab, nasopharyngeal_swab]).
test_definition(measles_igm, "IgM к вирусу кори", serology, [serum]).
test_definition(rubella_igm, "IgM к вирусу краснухи", serology, [serum]).
test_definition(vzv_pcr, "PCR на VZV", pcr, [skin_lesion]).
test_definition(gas_radt, "Экспресс-тест на антиген GAS", antigen, [throat_swab]).
test_definition(gas_throat_culture, "Посев на GAS", culture, [throat_swab]).
test_definition(ebv_serology_panel, "Панель антител EBV", serology, [serum]).
test_definition(stool_viral_pcr_panel, "Панель кишечных вирусов", pcr_panel, [stool]).
test_definition(stool_bacterial_culture, "Культуральные исследования кала", culture_panel, [stool]).
test_definition(anti_hav_igm, "IgM anti-HAV", serology, [serum]).
test_definition(liver_biochemistry_panel, "АЛТ и общий билирубин", biochemistry, [blood]).

% test_relevance/6
test_relevance(influenza, influenza_naat, influenza_viruses, etiologic, method_timing_and_context_required, test_influenza_influenza_naat).
test_relevance(covid19, sars_cov2_naat, sars_cov_2, etiologic, method_timing_and_context_required, test_covid19_sars_cov2_naat).
test_relevance(covid19, sars_cov2_antigen, sars_cov_2, etiologic, method_timing_and_context_required, test_covid19_sars_cov2_antigen).
test_relevance(pertussis, pertussis_pcr, bordetella_pertussis, etiologic, method_timing_and_context_required, test_pertussis_pertussis_pcr).
test_relevance(measles, measles_rtpcr, measles_virus, etiologic, method_timing_and_context_required, test_measles_measles_rtpcr).
test_relevance(measles, measles_igm, measles_virus, etiologic, method_timing_and_context_required, test_measles_measles_igm).
test_relevance(rubella, rubella_igm, rubella_virus, etiologic, method_timing_and_context_required, test_rubella_rubella_igm).
test_relevance(varicella, vzv_pcr, varicella_zoster_virus, etiologic, method_timing_and_context_required, test_varicella_vzv_pcr).
test_relevance(gas_pharyngitis, gas_radt, streptococcus_pyogenes, etiologic, method_timing_and_context_required, test_gas_pharyngitis_gas_radt).
test_relevance(gas_pharyngitis, gas_throat_culture, streptococcus_pyogenes, etiologic, method_timing_and_context_required, test_gas_pharyngitis_gas_throat_culture).
test_relevance(norovirus_gastroenteritis, stool_viral_pcr_panel, noroviruses, etiologic, method_timing_and_context_required, test_norovirus_gastroenteritis_stool_viral_pcr_panel).
test_relevance(nontyphoidal_salmonellosis, stool_bacterial_culture, nontyphoidal_salmonella, etiologic, method_timing_and_context_required, test_nontyphoidal_salmonellosis_stool_bacterial_culture).
test_relevance(hepatitis_a, anti_hav_igm, hepatitis_a_virus, etiologic, method_timing_and_context_required, test_hepatitis_a_anti_hav_igm).
test_relevance(ebv_mononucleosis, ebv_serology_panel, vca_igm, etiologic, interpret_jointly, test_ebv_mononucleosis_ebv_serology_panel).
test_relevance(ebv_mononucleosis, ebv_serology_panel, vca_igg, etiologic, interpret_jointly, test_ebv_mononucleosis_ebv_serology_panel).
test_relevance(ebv_mononucleosis, ebv_serology_panel, ebna_igg, etiologic, interpret_jointly, test_ebv_mononucleosis_ebv_serology_panel).
test_relevance(rotavirus_gastroenteritis, stool_viral_pcr_panel, rotaviruses, etiologic, panel_must_include_target, test_rota_panel).
test_relevance(shigellosis, stool_bacterial_culture, shigella_species, etiologic, target_specific_culture_conditions, test_shigellosis_culture).
test_relevance(campylobacteriosis, stool_bacterial_culture, campylobacter_species, etiologic, target_specific_culture_conditions, test_campylobacteriosis_culture).
test_relevance(hepatitis_a, liver_biochemistry_panel, alt, supportive, laboratory_reference_required, test_hepatitis_a_liver_biochemistry_panel).
test_relevance(hepatitis_a, liver_biochemistry_panel, total_bilirubin, supportive, laboratory_reference_required, test_hepatitis_a_liver_biochemistry_panel).
test_relevance(scarlet_fever, gas_radt, streptococcus_pyogenes, etiologic, clinical_context_required, test_scarlet_gas_radt).
test_relevance(scarlet_fever, gas_throat_culture, streptococcus_pyogenes, etiologic, clinical_context_required, test_scarlet_gas_throat_culture).

% test_analyte/5
test_analyte(influenza_naat, influenza_viruses, influenza_viruses, qualitative, not_applicable).
test_analyte(sars_cov2_naat, sars_cov_2, sars_cov_2, qualitative, not_applicable).
test_analyte(sars_cov2_antigen, sars_cov_2, sars_cov_2, qualitative, not_applicable).
test_analyte(pertussis_pcr, bordetella_pertussis, bordetella_pertussis, qualitative, not_applicable).
test_analyte(measles_rtpcr, measles_virus, measles_virus, qualitative, not_applicable).
test_analyte(measles_igm, measles_virus, measles_virus, qualitative, not_applicable).
test_analyte(rubella_igm, rubella_virus, rubella_virus, qualitative, not_applicable).
test_analyte(vzv_pcr, varicella_zoster_virus, varicella_zoster_virus, qualitative, not_applicable).
test_analyte(gas_radt, streptococcus_pyogenes, streptococcus_pyogenes, qualitative, not_applicable).
test_analyte(gas_throat_culture, streptococcus_pyogenes, streptococcus_pyogenes, qualitative, not_applicable).
test_analyte(anti_hav_igm, hepatitis_a_virus, hepatitis_a_virus, qualitative, not_applicable).
test_analyte(ebv_serology_panel, vca_igm, epstein_barr_virus, qualitative, not_applicable).
test_analyte(ebv_serology_panel, vca_igg, epstein_barr_virus, qualitative, not_applicable).
test_analyte(ebv_serology_panel, ebna_igg, epstein_barr_virus, qualitative, not_applicable).
test_analyte(stool_viral_pcr_panel, noroviruses, noroviruses, qualitative, not_applicable).
test_analyte(stool_viral_pcr_panel, rotaviruses, rotaviruses, qualitative, not_applicable).
test_analyte(stool_bacterial_culture, nontyphoidal_salmonella, nontyphoidal_salmonella, qualitative, not_applicable).
test_analyte(stool_bacterial_culture, shigella_species, shigella_species, qualitative, not_applicable).
test_analyte(stool_bacterial_culture, campylobacter_species, campylobacter_species, qualitative, not_applicable).
test_analyte(liver_biochemistry_panel, alt, liver_markers, numeric, units_per_litre).
test_analyte(liver_biochemistry_panel, total_bilirubin, liver_markers, numeric, micromoles_per_litre).

% test_limit/2
test_limit(sars_cov2_antigen, "Отрицательный антигенный тест не исключает SARS-CoV-2-инфекцию.").
test_limit(rubella_igm, "Возможны ложноположительные результаты; не скрининг иммунитета.").
test_limit(ebv_serology_panel, "Изолированный IgG не доказывает острую инфекцию; оценивать сочетание маркеров.").
test_limit(stool_bacterial_culture, "Учебная группа исследований; мишени и условия посева должны быть явно указаны.").
test_limit(stool_viral_pcr_panel, "Панель должна включать каждую заявленную мишень; неизученная мишень не отрицательна.").
test_limit(liver_biochemistry_panel, "Неспецифические маркеры; единицы и референсы берутся из лаборатории.").

% chronic_condition/2
chronic_condition(asthma, "Бронхиальная астма").
chronic_condition(copd, "ХОБЛ").
chronic_condition(diabetes, "Сахарный диабет").
chronic_condition(chronic_heart_disease, "Хроническая болезнь сердца").
chronic_condition(chronic_kidney_disease, "Хроническая болезнь почек").
chronic_condition(chronic_liver_disease, "Хроническая болезнь печени").
chronic_condition(chronic_neurologic_disease, "Хроническое неврологическое заболевание").
chronic_condition(chronic_blood_disease, "Хроническая болезнь крови").
chronic_condition(hiv_infection, "ВИЧ-инфекция").
chronic_condition(malignancy, "Злокачественное новообразование").

% condition_risk/5
condition_risk(influenza, asthma, complication_risk, condition_subtype_and_activity_required, risk_flu_asthma).
condition_risk(influenza, copd, complication_risk, condition_subtype_and_activity_required, risk_flu_copd).
condition_risk(influenza, diabetes, complication_risk, condition_subtype_and_activity_required, risk_flu_diabetes).
condition_risk(influenza, chronic_heart_disease, complication_risk, condition_subtype_and_activity_required, risk_flu_chronic_heart_disease).
condition_risk(influenza, chronic_kidney_disease, complication_risk, condition_subtype_and_activity_required, risk_flu_chronic_kidney_disease).
condition_risk(influenza, chronic_liver_disease, complication_risk, condition_subtype_and_activity_required, risk_flu_chronic_liver_disease).
condition_risk(influenza, chronic_neurologic_disease, complication_risk, condition_subtype_and_activity_required, risk_flu_chronic_neurologic_disease).
condition_risk(influenza, chronic_blood_disease, complication_risk, condition_subtype_and_activity_required, risk_flu_chronic_blood_disease).
condition_risk(influenza, hiv_infection, complication_risk, immunosuppression_required, risk_flu_hiv_infection).
condition_risk(influenza, malignancy, complication_risk, immunosuppression_required, risk_flu_malignancy).

% disease_stage/5
disease_stage(pertussis_catarrhal, pertussis, "Катаральная стадия", 1, stage_pertussis_catarrhal).
disease_stage(pertussis_paroxysmal, pertussis, "Пароксизмальная стадия", 2, stage_pertussis_paroxysmal).
disease_stage(pertussis_convalescent, pertussis, "Реконвалесценция", 3, stage_pertussis_convalescent).
disease_stage(measles_prodrome, measles, "Продромальный период", 1, stage_measles_prodrome).
disease_stage(measles_rash, measles, "Период сыпи", 2, stage_measles_rash).

% stage_coverage/2
stage_coverage(influenza, not_curated).
stage_coverage(covid19, not_curated).
stage_coverage(pertussis, partial).
stage_coverage(measles, partial).
stage_coverage(rubella, not_curated).
stage_coverage(varicella, not_curated).
stage_coverage(scarlet_fever, not_curated).
stage_coverage(gas_pharyngitis, not_curated).
stage_coverage(ebv_mononucleosis, not_curated).
stage_coverage(norovirus_gastroenteritis, not_curated).
stage_coverage(rotavirus_gastroenteritis, not_curated).
stage_coverage(nontyphoidal_salmonellosis, not_curated).
stage_coverage(shigellosis, not_curated).
stage_coverage(campylobacteriosis, not_curated).
stage_coverage(hepatitis_a, not_curated).

% stage_symptom/3
stage_symptom(pertussis_catarrhal, rhinorrhea, stage_sym_pertussis_catarrhal_rhinorrhea).
stage_symptom(pertussis_paroxysmal, paroxysmal_cough, stage_sym_pertussis_paroxysmal_paroxysmal_cough).
stage_symptom(pertussis_paroxysmal, inspiratory_whoop, stage_sym_pertussis_paroxysmal_inspiratory_whoop).
stage_symptom(pertussis_paroxysmal, posttussive_vomiting, stage_sym_pertussis_paroxysmal_posttussive_vomiting).
stage_symptom(measles_prodrome, fever, stage_sym_measles_prodrome_fever).
stage_symptom(measles_prodrome, cough, stage_sym_measles_prodrome_cough).
stage_symptom(measles_prodrome, rhinorrhea, stage_sym_measles_prodrome_rhinorrhea).
stage_symptom(measles_prodrome, conjunctivitis, stage_sym_measles_prodrome_conjunctivitis).
stage_symptom(measles_rash, maculopapular_rash, stage_sym_measles_rash_maculopapular_rash).

% season_profile/5
season_profile(influenza, united_states, peak_months([12, 1, 2]), general_description_no_forecast, season_influenza).
season_profile(rubella, temperate_climate, season_description(late_winter_early_spring), general_description_no_forecast, season_rubella).
season_profile(rotavirus_gastroenteritis, united_states_temperate, season_description(winter_spring), general_description_no_forecast, season_rotavirus_gastroenteritis).
season_profile(norovirus_gastroenteritis, united_states, frequent_outbreak_months([11, 12, 1, 2, 3, 4]), general_description_no_forecast, season_norovirus_gastroenteritis).
season_profile(campylobacteriosis, united_states, season_description(summer_more_than_winter), general_description_no_forecast, season_campylobacteriosis).

% local_seasonality_status/3
local_seasonality_status(influenza, russia, not_curated).
local_seasonality_status(covid19, russia, not_curated).
local_seasonality_status(pertussis, russia, not_curated).
local_seasonality_status(measles, russia, not_curated).
local_seasonality_status(rubella, russia, not_curated).
local_seasonality_status(varicella, russia, not_curated).
local_seasonality_status(scarlet_fever, russia, not_curated).
local_seasonality_status(gas_pharyngitis, russia, not_curated).
local_seasonality_status(ebv_mononucleosis, russia, not_curated).
local_seasonality_status(norovirus_gastroenteritis, russia, not_curated).
local_seasonality_status(rotavirus_gastroenteritis, russia, not_curated).
local_seasonality_status(nontyphoidal_salmonellosis, russia, not_curated).
local_seasonality_status(shigellosis, russia, not_curated).
local_seasonality_status(campylobacteriosis, russia, not_curated).
local_seasonality_status(hepatitis_a, russia, not_curated).

% treatment_reference/4
treatment_reference(supportive_care, "Поддерживающая помощь", supportive, "Справочный подход; конкретные меры определяет врач.").
treatment_reference(rehydration, "Восполнение жидкости", supportive, "Справочные сведения о восполнении жидкости; путь и объём не назначаются системой.").
treatment_reference(influenza_antivirals, "Противовирусная терапия гриппа", etiologic, "Сведения о существовании терапии; выбор и сроки определяет врач.").
treatment_reference(covid_antivirals, "Противовирусная терапия COVID-19", etiologic, "Применимость зависит от риска, сроков и взаимодействий; не назначение.").
treatment_reference(pertussis_antibiotics, "Антибактериальная терапия коклюша", etiologic, "Назначение и выбор препарата остаются за врачом.").
treatment_reference(gas_antibiotics, "Антибактериальная терапия GAS-инфекции", etiologic, "Справочный подход при подтверждённой инфекции по применимым рекомендациям.").
treatment_reference(amoxicillin_reference, "Амоксициллин: справочная карточка", etiologic, "Пример МНН для справочника ограничений; не персональное назначение.").
treatment_reference(ampicillin_reference, "Ампициллин: справочная карточка", etiologic, "Карточка для предупреждения при мононуклеозе; показания здесь не определены.").
treatment_reference(aspirin_reference, "Ацетилсалициловая кислота: справочная карточка", supportive, "Карточка для предупреждения при ветряной оспе у детей; не рекомендация применения.").
treatment_reference(loperamide_reference, "Лоперамид: справочная карточка", supportive, "Карточка ограничения при диарее с кровью; не рекомендация применения.").

% treatment_indication/4
treatment_indication(influenza, influenza_antivirals, reference_only_clinician_decision, treat_influenza_influenza_antivirals).
treatment_indication(covid19, covid_antivirals, reference_only_clinician_decision, treat_covid19_covid_antivirals).
treatment_indication(pertussis, pertussis_antibiotics, reference_only_clinician_decision, treat_pertussis_pertussis_antibiotics).
treatment_indication(measles, supportive_care, reference_only_clinician_decision, treat_measles_supportive_care).
treatment_indication(rubella, supportive_care, reference_only_clinician_decision, treat_rubella_supportive_care).
treatment_indication(varicella, supportive_care, reference_only_clinician_decision, treat_varicella_supportive_care).
treatment_indication(scarlet_fever, gas_antibiotics, reference_only_clinician_decision, treat_scarlet_fever_gas_antibiotics).
treatment_indication(gas_pharyngitis, gas_antibiotics, reference_only_clinician_decision, treat_gas_pharyngitis_gas_antibiotics).
treatment_indication(gas_pharyngitis, amoxicillin_reference, reference_only_clinician_decision, treat_gas_pharyngitis_amoxicillin_reference).
treatment_indication(ebv_mononucleosis, supportive_care, reference_only_clinician_decision, treat_ebv_mononucleosis_supportive_care).
treatment_indication(norovirus_gastroenteritis, rehydration, reference_only_clinician_decision, treat_norovirus_gastroenteritis_rehydration).
treatment_indication(rotavirus_gastroenteritis, rehydration, reference_only_clinician_decision, treat_rotavirus_gastroenteritis_rehydration).
treatment_indication(nontyphoidal_salmonellosis, rehydration, reference_only_clinician_decision, treat_nontyphoidal_salmonellosis_rehydration).
treatment_indication(shigellosis, rehydration, reference_only_clinician_decision, treat_shigellosis_rehydration).
treatment_indication(campylobacteriosis, rehydration, reference_only_clinician_decision, treat_campylobacteriosis_rehydration).
treatment_indication(hepatitis_a, supportive_care, reference_only_clinician_decision, treat_hepatitis_a_supportive_care).

% contraindication/4
contraindication(amoxicillin_serious_beta_lactam_hypersensitivity, "Тяжёлая реакция гиперчувствительности на амоксициллин или другие бета-лактамы в анамнезе", absolute, history(serious_beta_lactam_hypersensitivity)).
contraindication(amoxicillin_mono_warning, "Избегать амоксициллина при инфекционном мононуклеозе", precaution, disease_context(ebv_mononucleosis)).
contraindication(ampicillin_mono_warning, "Избегать ампициллина при инфекционном мононуклеозе", precaution, disease_context(ebv_mononucleosis)).
contraindication(aspirin_child_varicella, "Не использовать аспирин у детей с ветряной оспой", precaution, all([age_group(child), disease_context(varicella)])).
contraindication(loperamide_bloody_diarrhea, "Не использовать лоперамид при диарее с кровью", precaution, symptom_context(blood_in_stool)).

% treatment_restriction/4
treatment_restriction(amoxicillin_reference, amoxicillin_serious_beta_lactam_hypersensitivity, warn_no_automatic_prescribing, restriction_amoxicillin_serious_beta_lactam_hypersensitivity).
treatment_restriction(amoxicillin_reference, amoxicillin_mono_warning, warn_no_automatic_prescribing, restriction_amoxicillin_mono_warning).
treatment_restriction(ampicillin_reference, ampicillin_mono_warning, warn_no_automatic_prescribing, restriction_ampicillin_mono_warning).
treatment_restriction(aspirin_reference, aspirin_child_varicella, warn_no_automatic_prescribing, restriction_aspirin_child_varicella).
treatment_restriction(loperamide_reference, loperamide_bloody_diarrhea, warn_no_automatic_prescribing, restriction_loperamide_bloody_diarrhea).

% restriction_coverage/2
restriction_coverage(supportive_care, partial_not_safety_confirmation).
restriction_coverage(rehydration, partial_not_safety_confirmation).
restriction_coverage(influenza_antivirals, partial_not_safety_confirmation).
restriction_coverage(covid_antivirals, partial_not_safety_confirmation).
restriction_coverage(pertussis_antibiotics, partial_not_safety_confirmation).
restriction_coverage(gas_antibiotics, partial_not_safety_confirmation).
restriction_coverage(amoxicillin_reference, partial_not_safety_confirmation).
restriction_coverage(ampicillin_reference, partial_not_safety_confirmation).
restriction_coverage(aspirin_reference, partial_not_safety_confirmation).
restriction_coverage(loperamide_reference, partial_not_safety_confirmation).

% symptom_state/1
symptom_state(present).
symptom_state(absent).
symptom_state(unknown).

% severity_level/1
severity_level(mild).
severity_level(moderate).
severity_level(severe).
severity_level(unknown).

% knowledge_version/1
knowledge_version(stage5_v1).

% weight_policy/3
weight_policy(stage4_weight_policy_v1, [1, 2, 3], educational_not_clinical_probability).

% Medical interpretation constants verified on 2026-12-10; no patient rules here.
medical_inference_policy(emergency_symptom, signal(dyspnea, emergency_assessment), emergency_dyspnea).
medical_inference_policy(ebv_recent_pattern, markers(vca_igm, positive, ebna_igg, negative), ebv_recent_pattern).
medical_inference_policy(test_timing, window(pertussis_pcr, cough, 672), pertussis_pcr_timing).
