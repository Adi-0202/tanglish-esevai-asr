# Agreement test: 20 situations (P1)

**Purpose:** check that owner and friend write the same audio the same way. These clips are **not** part of the dataset (not train, dev or test). Keep the audio out of git (`data/agreement_test/*.m4a` etc. are ignored by `.gitignore`).

**Owner:** record each situation on your phone in natural Tanglish, about 10 s, in your own words (do not read the words below as a sentence). Name files `agr_01` … `agr_20`. Speak normally: include fillers, a false start or two, numbers and codes, as in real life.

**Then:** owner types `owner.txt`, friend types `friend.txt` (one line per clip, `agr_01<TAB>text`), **without looking at each other's**, using only `docs/transcription_guide.md`. Then run:

```bash
.venv/bin/python src/compare_transcripts.py data/agreement_test/owner.txt data/agreement_test/friend.txt
```

| # | Situation (say it your way) | Must include |
|---|---|---|
| 01 | Tell a friend the OTP did not come when you tried to log in to the e-Sevai portal | OTP, portal, login |
| 02 | Ask which documents are needed for a nativity certificate | nativity certificate, aadhaar, ration card |
| 03 | Say you paid the fee but the payment failed and money was cut | fee, 60, payment failed |
| 04 | Read out your (dummy) application number and ask the status | application number TN-60318-20451, status |
| 05 | Ask how many days the income certificate takes | income certificate, 15 days |
| 06 | Tell someone to upload the photo and signature in JPEG | upload, photo, signature, JPEG |
| 07 | Ask whether patta transfer can be done online in Tamil Nilam | பட்டா, transfer, தமிழ் நிலம் |
| 08 | Complain that your name is wrong in the smart card | smart card, name correction |
| 09 | Ask the e-Sevai operator about service code REV-103 and the service charge | REV-103, service charge |
| 10 | Say the CAN number is not linked with your mobile number | CAN, mobile number |
| 11 | Ask a college friend about Pudhumai Penn scholarship eligibility | புதுமைப் பெண், scholarship, eligible |
| 12 | Tell your father to bring the EB bill and the service number | EB bill, service number |
| 13 | Say the application got rejected and you must re-apply | rejected, re-apply / again apply |
| 14 | Ask where to download the acknowledgement slip as PDF | download, acknowledgement slip, PDF |
| 15 | Ask whether the VAO or the taluk office signs the certificate | VAO, taluk office |
| 16 | Give a (dummy) mobile number to the operator | 98765 43210 |
| 17 | Ask about the first graduate certificate for engineering admission | first graduate certificate |
| 18 | Say the website shows a server error since morning | website, server, error |
| 19 | Ask how to check FIR status online | FIR, status, online |
| 20 | Ask the fee for a learners licence and the date of the slot | learners licence, fee, date |

---

# Round 2 (SKIPPED, spare situations; see D-021)

Same steps as round 1. Name the files `agr_21` … `agr_30`. Type them into **new** files `owner_r2.txt` and `friend_r2.txt` (one line per clip, `agr_21: text`), each person on their own, using guide **v0.2**. Then run:

```bash
.venv/bin/python src/compare_transcripts.py data/agreement_test/owner_r2.txt data/agreement_test/friend_r2.txt
```

Goal: WER ≤ 3 % and no new kind of difference, then we freeze the guide as v1.0.

Each situation tests one of the rules that caused differences in round 1 (shown in the last column, for you only; don't tell the speaker).

| # | Situation (say it your way) | Must include | Tests rule |
|---|---|---|---|
| 21 | Tell the operator you need a photo and signature and aadhaar, all three, to apply for a community certificate | photo, signature, aadhaar, community certificate | R5 `உம்` ("photo-vum signature-um") |
| 22 | Say the site shows "payment failed" and the operator said it is a server problem | payment failed, server problem | R5b `னு` ("failed-nu sonnaanga") |
| 23 | Give your (dummy) mobile number and application number to the helpline | 94430 12345, TN-71145-50982 | R6 one block |
| 24 | Call your mother and ask her to bring the ration card and smart card, using "amma" at the end of the sentence | ration card, smart card, amma | R21 merged words ("kondu vaangamma") |
| 25 | Ask your friend what their name is on the legal heir certificate and whether it is correct now | பேரு / பேர், legal heir certificate, இப்ப / இப்போ | R20 spoken forms |
| 26 | Ask whether you should go to the taluk office or the e-sevai centre for an OBC certificate | taluk office, e-sevai centre, OBC certificate | R10 Latin `office`, R17 `centre` |
| 27 | Ask about renewing a driving licence and the fee for it | driving licence, renewal, fee | R17 `licence` |
| 28 | Ask about the Pudhumai Penn scheme for your sister, and whether it comes through DBT | புதுமை பெண், DBT, bank account | R11 official spelling |
| 29 | Say service code REV-114 was rejected and you got a "returned application" | REV-114, rejected, returned application | R7 code, R8 code + ending |
| 30 | Ask the VAO for the patta and chitta for survey number 245/2B | VAO, பட்டா, சிட்டா, survey number, 245/2B | R11 Tamil names, R7 code with `/` |
