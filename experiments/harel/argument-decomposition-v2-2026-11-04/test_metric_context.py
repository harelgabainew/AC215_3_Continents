from ground_natural import reviewed_mentions


def test_core_pce_does_not_accumulate_generic_inflation_definitions():
    text='Core PCE inflation rose from January 2020 to February 2020.'
    matches=reviewed_mentions(text)
    assert len(matches)==1
    assert matches[0]['reading']['series']==['PCEPILFE']
    assert matches[0]['reading']['transform']=='yoy'
    assert text[matches[0]['start']:matches[0]['end']]==matches[0]['text']


def test_specific_unemployment_population_outranks_general_substring():
    matches=reviewed_mentions('Black unemployment rose from January 2020 to February 2020.')
    assert [m['reading']['series'] for m in matches]==[['LNS14000006']]
