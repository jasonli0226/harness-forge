import pytest

from mailmerge import Campaign, MissingField, Template


def make_template():
    return Template("Hi $name, use $code. -- $sender", defaults={"code": "WELCOME10"})


def test_render_leaves_inputs_alone():
    template = make_template()
    values = {"name": "Ann", "code": "VIP50", "sender": "Shop"}
    template.render(values)
    assert template.defaults == {"code": "WELCOME10"}
    assert values == {"name": "Ann", "code": "VIP50", "sender": "Shop"}


def test_campaign_recipients_do_not_leak():
    campaign = Campaign(make_template(), shared={"sender": "Shop"})
    out = campaign.messages([
        {"name": "Ann", "code": "VIP50"},
        {"name": "Bob"},
        {"name": "Cy", "sender": "Cy's rep"},
        {"name": "Di"},
    ])
    assert out == [
        "Hi Ann, use VIP50. -- Shop",
        "Hi Bob, use WELCOME10. -- Shop",
        "Hi Cy, use WELCOME10. -- Cy's rep",
        "Hi Di, use WELCOME10. -- Shop",
    ]


def test_campaign_shared_values_unchanged():
    campaign = Campaign(make_template(), shared={"sender": "Shop", "code": "SPRING"})
    campaign.messages([{"name": "Ann", "code": "VIP50"}])
    assert campaign.shared == {"sender": "Shop", "code": "SPRING"}
    assert campaign.messages([{"name": "Bob"}]) == ["Hi Bob, use SPRING. -- Shop"]


def test_missing_field_after_earlier_render():
    template = make_template()
    template.render({"name": "Ann", "sender": "Shop"})
    with pytest.raises(MissingField):
        template.render({"name": "Bob"})


def test_fields():
    assert make_template().fields() == ["code", "name", "sender"]
