"""Checks for the P6 tools: .venv/bin/python src/test_p6.py"""
from p6_prepare import DRAFT_SPLITS, tidy_draft

CASES = {
    "service code r e v one zero five token sixty eight": "service code REV-105 token 68",
    "service code REV one zero three": "service code REV-103",
    "code i g r four zero three": "code IGR-403",
    "application number TN seven nine seven two three eight one three seven eight save": "application number TN-79723-81378 save",
    "survey number three one five by seven c அதுக்கு": "survey number 315/7C அதுக்கு",
    "number ஐம்பத்தி மூணு slash ஆறு": "number ஐம்பத்தி மூணு slash ஆறு",
    "four eighty by nine b": "480/9B",
    "fifty three by six a நிலத்துக்கு": "53/6A நிலத்துக்கு",
    "nine five two eight zero four seven nine double four": "9528047944",
    "a register க்கு fee one twenty rupees": "a-register க்கு fee 120 rupees",
    "fee two fifty": "fee 250", "year two thousand one": "year 2001", "nineteen ninety eight": "1998",
    "two thousand ரூபாய்": "2000 ரூபாய்", "fee hundred rupees": "fee 100 rupees",
    "two thousand five hundred": "2500", "token eighty five": "token 85",
    "zero balance account": "zero balance account",
    "a a y card": "AAY card", "double check பண்ணு": "double check பண்ணு",
    "PDS five zero two ல": "PDS-502 ல",
    "PDF five zero two": "PDF 502",            # a mishearing stays visible, it is not repaired from the card
    "office by bus": "office by bus",
}
if __name__ == "__main__":
    bad = [(k, tidy_draft(k), v) for k, v in CASES.items() if tidy_draft(k) != v]
    for b in bad:
        print("FAIL:", b)
    assert "test" not in DRAFT_SPLITS
    print("ALL OK" if not bad else f"{len(bad)} FAILED")
    raise SystemExit(bool(bad))
