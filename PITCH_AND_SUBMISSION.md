# Pitch, submission and impact guide

## 0. Rules to respect (from the welcome deck)
- Deck: **single PDF, max 12 slides**; title slide must show **Team Name + all member names** (Matched Team 275).
- **Everything public**: GitHub repo with a comprehensive README explaining deployment.
- **Demo video: max 10 MB** (MP4, MOV or MKV). Use 720p, about 2 minutes.
- **No late submissions**. Portal shows deadline **30 Nov 2026, 10:59 PM GMT**. Submit at least 2 hours early. The track must be picked by the team leader first, or you cannot submit.
- Also share your DP profile (getdp.co/hackathon-2026) with #10AlyticsGlobalHackaton #SDG12 #10AlyticsHackathon2026. Engagement counts toward assessment.
- Day 2 live pitch is 10 minutes. Judges value insights, answering questions with conviction, and time management.

## 1. Twelve-slide deck
1. **Title:** Health System Resilience Engine · Team 275 · names · one line: "Serve more patients from what we already have."
2. **The problem:** pandemic strain, waiting lists, and every new bed costs supplies, energy and emissions (SDG 12).
3. **The data and who it is for:** 32 countries, 212 regions, 28 quarters; user = a regional health authority board. State the data is synthetic.
4. **Finding 1, the shock:** ICU 72.3 → 81.8 → 71.8%; back by 2023 Q3. (chart: indexed lines)
5. **Finding 2, the hangover:** ED 4-hour low 64.6% in 2022 Q3, still 9.6 pts below baseline; 32 of 32 countries over 5 pts short; waits peaked 17.1 weeks.
6. **Who is strained, who recovered:** scorecard scatter. UK is #1 on strain (index 93).
7. **Efficiency frontier:** money alone does not buy performance.
8. **The lever is workforce:** ~1 ED point per burnout point within region; ICU null result shown honestly.
9. **Hidden capacity (our SDG 12 contribution):** ~4.9% of occupied bed-days recoverable; at 50% capture about 95 M bed-days a year and 350 k bed-equivalents without building.
10. **Product demo:** screenshots of the app, the what-if slider, the hidden-capacity sliders.
11. **Impact, scalability, limits:** how a board uses it; extends to real data; no supply or energy fields exist, emissions only from user input; associations not causation.
12. **Recommendations and ask:** (1) workforce retention in the 5 highest-strain systems, (2) target the top 10 regions for length-of-stay and readmission programmes, (3) track ED 4-hour as the recovery KPI, not ICU.

## 2. Three-minute pitch script
**Hook (20s):** "Everyone says health systems recovered because ICUs are no longer full. In our data, that is true, and it is the wrong thing to measure."
**Finding (40s):** "ICU occupancy is back to 72% by 2023. But emergency departments are still nine and a half points below pre-pandemic, in every one of 32 countries. Elective waits peaked at 17 weeks."
**Why (40s):** "Inside the same region, ED performance drops about a point for every point of staff burnout. ICU does not respond. The problem moved from beds to people."
**SDG 12 (40s):** "You do not fix that by building beds. Our engine finds 4.9% of occupied bed-days lost to stays and readmissions that the best regions in the same country avoid. Capture half and that is about 95 million bed-days a year, without new buildings, supplies or construction emissions."
**Honesty (20s):** "The data is synthetic and has no supply or energy fields, so we do not claim emissions numbers. We show where we found nothing, too."
**Close (20s):** "Three actions: protect the workforce in the most strained systems, target the top ten regions for stay and readmission reduction, and track ED speed as the recovery KPI."

## 3. Likely judge questions and strong answers
- **"Is this causal?"** No. Within-region associations over time; treat as planning estimates to validate in a pilot.
- **"Why not crude mortality in efficiency?"** Not age-standardised, so it would reward young populations.
- **"Where is supply waste and the environment?"** Not in the dataset. We convert capacity to beds not built and let the user enter their own emissions factor. We refuse to invent one.
- **"Why a within-country benchmark?"** Length-of-stay differs a lot between countries (case mix, definitions). Comparing like with like makes the gap recoverable.
- **"How does it scale?"** Same pipeline on real hospital feeds; new country = new rows.

## 4. Demo video storyboard (about 2 min, under 10 MB)
0:00 problem line · 0:15 story tab · 0:40 scorecard, click UK · 1:00 workforce what-if (UK, 5 points) · 1:25 hidden capacity sliders · 1:50 method tab and footer · 2:00 close.
Record 720p at 15 fps, compress with HandBrake (target video bitrate about 1,000 kbps) and check the file size.

## 5. Impact assessment (paste into the portal)
- **Operational:** ~4.9% of occupied bed-days are recoverable (full gap); the app reports the realistic share by user-chosen capture rate.
- **Resource and environment:** capacity gain equals beds not built; emissions only on user input.
- **Metrics to track after adoption:** average length of stay vs best-quartile benchmark, 30-day readmission, ED 4-hour %, elective wait (weeks), burnout index.

## 6. Final checklist
- [ ] Team leader picked Health track
- [ ] Repo public, README complete, app deployed, link tested in a private window
- [ ] Deck ≤ 12 slides, team name and all names on slide 1, exported as one PDF
- [ ] Video < 10 MB
- [ ] Synthetic-data footer on every chart
- [ ] DP profile shared with hashtags
- [ ] Submitted 2+ hours before the deadline
