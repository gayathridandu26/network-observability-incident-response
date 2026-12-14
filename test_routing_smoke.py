from routing_smoke import bgp_state,ospf_state
import pytest

def test_bgp_up_down():
    assert bgp_state({'ipv4Unicast':{'peers':{'172.30.85.12':{'state':'Established'}}}})=='up'
    assert bgp_state({'peers':{'172.30.85.12':{'state':'Active'}}})=='down'

def test_ospf_up_down():
    assert ospf_state({'neighbors':{'172.30.85.12':[{'nbrState':'Full/DR'}]}})=='up'
    assert ospf_state({'neighbors':{}})=='down'

def test_unknown_schema():
    with pytest.raises(ValueError):bgp_state({'unexpected':1})
    with pytest.raises(ValueError):ospf_state({'unexpected':1})
