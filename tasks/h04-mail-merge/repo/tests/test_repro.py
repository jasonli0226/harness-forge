from mailmerge import Template


def test_default_code_is_used_after_a_personal_one():
    template = Template("Hi $name, use code $code.", defaults={"code": "WELCOME10"})
    assert template.render({"name": "Ann", "code": "VIP50"}) == "Hi Ann, use code VIP50."
    assert template.render({"name": "Bob"}) == "Hi Bob, use code WELCOME10."
