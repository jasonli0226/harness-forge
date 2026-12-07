from mailmerge import Campaign, Template


def test_default_code_is_used_after_a_personal_one():
    template = Template("Hi $name, use code $code.", defaults={"code": "WELCOME10"})
    campaign = Campaign(template)
    assert campaign.messages([{"name": "Ann", "code": "VIP50"}, {"name": "Bob"}]) == [
        "Hi Ann, use code VIP50.",
        "Hi Bob, use code WELCOME10.",
    ]
