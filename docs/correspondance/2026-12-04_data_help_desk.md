Hello,

I am a Master's student in econometrics working on food price integration in Benin using the dataset "Monthly food price estimates by product and market" (BEN_2021_RTFP_v02_M, version 2026-11-17, producer: Bo Pieter Johannes Andrée). I have four questions that the metadata do not answer.

1. Unprefixed columns (e.g. maize, rice, yam). The data dictionary gives no description for them. My checks suggest they are the prices observed in the underlying WFP/FAO surveys, left empty when no survey exists (their non-missing shares match the coverage figures in the ticker file within about 1.5 percentage points). Can you confirm this?

2. Repeated values. In these columns, many market-product series show exactly the same price for long runs. For example, the rice median stays at 532 XOF/kg for most of 2022 and early 2023, and at several markets (e.g. Dantokpa, Kétou, Karimama) every month of 2025-2026 falls in a run of at least 6 identical values. Are non-empty values in these columns always newly collected prices, or can they be carried forward from earlier months by the source or by your processing?

3. Observed price versus the c_ (close) estimate. In about 92% of cases the observed price equals c_, but in the others they differ, sometimes strongly. Example: maize at Bembèrèkè around September-October 2022, where an observed value near 130 XOF/kg sits next to a c_ value near 330 and the following months stay near 120. When they differ, which one should be treated as the more reliable measure?

4. Last month. The details file gives the end of the observation period as October 2026, while the data run to November 2026. Is November 2026 a provisional estimate?

Thank you for your time. I will cite the dataset as indicated in the metadata.

Best regards,
Yves GODONOU
University d'Abomey- Calavi