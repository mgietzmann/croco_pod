# River sources

Built by `alligator.rivers` (0.1.0) on 2026-12-11. Design: `alligator/design/rivers.md`.

## Summary

- GloFAS river ends in the grid's box with mean >= 1 m3/s: 680, 2704 m3/s
- kept: 448 rivers (448 by the 90% share, then overrides), GloFAS 2433 m3/s
- sources: 429, 2342 m3/s after gauges and overrides
- short channels: 48

## Overrides applied

- R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- R61.275N150.575W: delta: user (2026-12-04): spread over a delta; 2 km 04a had S < 0 (to -4.15) with all 2,541 m3/s through one face. Span: GNIS delta islands Barrel 150.634W, Big 150.620W, Delta 150.552W and the mouth point 150.576W; Ivan River (150.734W) stays its own
- R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows); winter: Knik gauge has no record (March and April), so Knik = GloFAS / 2
- R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)
- R60.625N148.425W: merge_into: user (2026-12-10, November v2; March 2026-12-11): its channel opened dead-end 3.1 m cells (368, 220-221) next to (220, 370), where March and November 04b blew up (STEP2D); merged into the neighbour 2 cells south

## Review items

- carved: source R60.175N144.275W (R60.175N144.275W) at (344, 340) dries in the wet_reference run: 4 cell(s) deepened to 3.22 m, to always-wet (340, 340)
- carved: source R60.425N144.725W (R60.425N144.725W) at (351, 326) dries in the wet_reference run: 5 cell(s) deepened to 3.43 m, to always-wet (346, 326)
- carved: source R60.375N151.275W (R60.375N151.275W) at (355, 136) dries in the wet_reference run: 2 cell(s) deepened to 8.17 m, to always-wet (355, 134)
- carved: source R59.025N154.175W (R59.025N154.175W) at (282, 54) dries in the wet_reference run: 3 cell(s) deepened to 2.97 m, to always-wet (284, 55)
- carved: source R60.575N151.225W (Kenai) at (364, 139) dries in the wet_reference run: 3 cell(s) deepened to 5.86 m, to always-wet (364, 136)
- carved: source R59.825N150.925W (R59.825N150.925W) at (322, 145) dries in the wet_reference run: 3 cell(s) deepened to 5.63 m, to always-wet (320, 144)
- carved: source R61.225N150.925W (R61.225N150.925W) at (402, 148) dries in the wet_reference run: 3 cell(s) deepened to 10.23 m, to always-wet (399, 148)
- carved: source R60.075N144.075W (R60.075N144.075W) at (338, 347) dries in the wet_reference run: 3 cell(s) deepened to 2.69 m, to always-wet (338, 344)
- short channel: source R60.075N144.075W (R60.075N144.075W) at (338, 347): 0 of 2 cells
- carved: source R61.475N149.325W (Knik) at (416, 192) dries in the wet_reference run: 7 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R60.425N145.525W (R60.425N145.525W) at (359, 304) dries in the wet_reference run: 3 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.275N144.825W (R60.275N144.825W) at (351, 325) dries in the wet_reference run: 5 cell(s) deepened to 3.96 m, to always-wet (346, 325)
- carved: source R60.925N151.725W (R60.925N151.725W) at (385, 124) dries in the wet_reference run: 4 cell(s) deepened to 9.58 m, to always-wet (385, 128)
- carved: source R60.475N144.775W (R60.475N144.775W 18/23) at (357, 318) dries in the wet_reference run: 8 cell(s) deepened to 2.11 m, to always-wet (349, 318)
- carved: source R58.975N153.625W (R58.975N153.625W) at (278, 70) dries in the wet_reference run: 1 cell(s) deepened to 3.72 m, to always-wet (279, 70)
- carved: source R60.925N150.025W (R60.925N150.025W) at (385, 175) dries in the wet_reference run: 3 cell(s) deepened to 8.83 m, to always-wet (388, 175)
- carved: source R59.775N151.825W (R59.775N151.825W) at (323, 121) dries in the wet_reference run: 1 cell(s) deepened to 8.22 m, to always-wet (323, 120)
- carved: source R61.275N150.575W (R61.275N150.575W 1/7) at (405, 160) dries in the wet_reference run: 5 cell(s) deepened to 9.28 m, to always-wet (400, 160)
- carved: source R61.275N150.575W (R61.275N150.575W 2/7) at (406, 159) dries in the wet_reference run: 6 cell(s) deepened to 9.88 m, to always-wet (400, 159)
- carved: source R61.275N150.575W (R61.275N150.575W 3/7) at (407, 159) dries in the wet_reference run: 7 cell(s) deepened to 9.88 m, to always-wet (400, 159)
- carved: source R61.275N150.575W (R61.275N150.575W 4/7) at (408, 155) dries in the wet_reference run: 7 cell(s) deepened to 6.89 m, to always-wet (401, 155)
- carved: source R61.275N150.575W (R61.275N150.575W 5/7) at (408, 156) dries in the wet_reference run: 8 cell(s) deepened to 13.77 m, to always-wet (400, 156)
- carved: source R61.275N150.575W (R61.275N150.575W 6/7) at (408, 157) dries in the wet_reference run: 8 cell(s) deepened to 12.19 m, to always-wet (400, 157)
- carved: source R61.275N150.575W (R61.275N150.575W 7/7) at (408, 158) dries in the wet_reference run: 8 cell(s) deepened to 10.91 m, to always-wet (400, 158)
- carved: source R60.675N152.075W (R60.675N152.075W) at (372, 114) dries in the wet_reference run: 4 cell(s) deepened to 4.87 m, to always-wet (371, 117)
- carved: source R61.475N149.325W (Matanuska) at (417, 192) dries in the wet_reference run: 8 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R60.375N144.875W (R60.375N144.875W) at (353, 321) dries in the wet_reference run: 6 cell(s) deepened to 2.51 m, to always-wet (347, 321)
- carved: source R59.175N154.225W (R59.175N154.225W) at (287, 53) dries in the wet_reference run: 1 cell(s) deepened to 5.53 m, to always-wet (287, 54)
- carved: source R60.825N151.025W (R60.825N151.025W) at (379, 145) dries in the wet_reference run: 2 cell(s) deepened to 10.00 m, to always-wet (381, 145)
- carved: source R58.625N153.875W (R58.625N153.875W) at (256, 62) dries in the wet_reference run: 1 cell(s) deepened to 5.55 m, to always-wet (255, 62)
- carved: source R60.425N145.675W (R60.425N145.675W) at (359, 298) dries in the wet_reference run: 1 cell(s) deepened to 2.26 m, to always-wet (358, 298)
- carved: source R61.275N150.275W (R61.275N150.275W) at (404, 167) dries in the wet_reference run: 2 cell(s) deepened to 9.66 m, to always-wet (402, 167)
- carved: source R58.275N154.325W (R58.275N154.325W) at (238, 49) dries in the wet_reference run: 1 cell(s) deepened to 3.64 m, to always-wet (238, 50)
- carved: source R60.325N144.975W (R60.325N144.975W) at (352, 321) dries in the wet_reference run: 5 cell(s) deepened to 2.51 m, to always-wet (347, 321)
- short channel: source R60.325N144.975W (R60.325N144.975W) at (352, 321): 1 of 2 cells
- carved: source R60.775N151.875W (R60.775N151.875W) at (377, 120) dries in the wet_reference run: 4 cell(s) deepened to 5.12 m, to always-wet (373, 120)
- carved: source R60.475N145.525W (R60.475N145.525W) at (360, 303) dries in the wet_reference run: 3 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R57.675N153.425W (R57.675N153.425W) at (205, 73) dries in the wet_reference run: 1 cell(s) deepened to 3.67 m, to always-wet (205, 72)
- carved: source R60.475N145.675W (R60.475N145.675W) at (361, 300) dries in the wet_reference run: 3 cell(s) deepened to 2.18 m, to always-wet (358, 300)
- carved: source R60.475N144.775W (R60.475N144.775W 9/23) at (355, 313) dries in the wet_reference run: 6 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- short channel: source R60.475N144.775W (R60.475N144.775W 9/23) at (355, 313): 1 of 2 cells
- carved: source R60.325N152.975W (R60.325N152.975W) at (346, 95) dries in the wet_reference run: 2 cell(s) deepened to 4.91 m, to always-wet (345, 96)
- carved: source R60.925N149.425W (R60.925N149.425W) at (385, 191) dries in the wet_reference run: 10 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R60.925N149.175W (R60.925N149.175W) at (385, 192) dries in the wet_reference run: 11 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R59.125N154.275W (R59.125N154.275W) at (286, 53) dries in the wet_reference run: 1 cell(s) deepened to 4.33 m, to always-wet (286, 54)
- carved: source R60.475N144.775W (R60.475N144.775W 2/23) at (352, 314) dries in the wet_reference run: 3 cell(s) deepened to 3.24 m, to always-wet (349, 314)
- short channel: source R60.475N144.775W (R60.475N144.775W 2/23) at (352, 314): 1 of 2 cells
- carved: source R61.475N149.475W (R61.475N149.475W) at (415, 190) dries in the wet_reference run: 4 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- carved: source R58.025N155.025W (R58.025N155.025W) at (223, 29) dries in the wet_reference run: 1 cell(s) deepened to 5.79 m, to always-wet (223, 30)
- carved: source R61.325N149.725W (R61.325N149.725W) at (408, 182) dries in the wet_reference run: 2 cell(s) deepened to 4.25 m, to always-wet (409, 181)
- carved: source R60.475N144.775W (R60.475N144.775W 1/23) at (352, 313) dries in the wet_reference run: 3 cell(s) deepened to 4.22 m, to always-wet (349, 313)
- short channel: source R60.475N144.775W (R60.475N144.775W 1/23) at (352, 313): 0 of 2 cells
- carved: source R60.475N144.775W (R60.475N144.775W 17/23) at (357, 317) dries in the wet_reference run: 8 cell(s) deepened to 2.16 m, to always-wet (349, 317)
- carved: source R58.625N153.725W (R58.625N153.725W) at (257, 67) dries in the wet_reference run: 1 cell(s) deepened to 6.69 m, to always-wet (256, 67)
- carved: source R61.125N149.975W (R61.125N149.975W) at (396, 175) dries in the wet_reference run: 5 cell(s) deepened to 9.93 m, to always-wet (391, 175)
- carved: source R61.425N149.775W (R61.425N149.775W) at (413, 182) dries in the wet_reference run: 1 cell(s) deepened to 5.30 m, to always-wet (412, 182)
- carved: source R60.575N152.175W (R60.575N152.175W) at (366, 111) dries in the wet_reference run: 1 cell(s) deepened to 6.17 m, to always-wet (365, 111)
- carved: source R61.275N150.625W (R61.275N150.625W) at (405, 154) dries in the wet_reference run: 4 cell(s) deepened to 7.52 m, to always-wet (401, 154)
- carved: source R59.875N153.225W (R59.875N153.225W) at (326, 82) dries in the wet_reference run: 3 cell(s) deepened to 2.13 m, to always-wet (325, 84)
- carved: source R60.475N144.775W (R60.475N144.775W 3/23) at (352, 315) dries in the wet_reference run: 3 cell(s) deepened to 2.27 m, to always-wet (349, 315)
- short channel: source R60.475N144.775W (R60.475N144.775W 3/23) at (352, 315): 1 of 2 cells
- carved: source R60.475N144.775W (R60.475N144.775W 6/23) at (354, 313) dries in the wet_reference run: 5 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- short channel: source R60.475N144.775W (R60.475N144.775W 6/23) at (354, 313): 0 of 2 cells
- carved: source R60.475N144.775W (R60.475N144.775W 7/23) at (354, 316) dries in the wet_reference run: 6 cell(s) deepened to 3.78 m, to always-wet (348, 316)
- short channel: source R60.475N144.775W (R60.475N144.775W 7/23) at (354, 316): 0 of 2 cells
- carved: source R60.475N144.775W (R60.475N144.775W 8/23) at (354, 320) dries in the wet_reference run: 7 cell(s) deepened to 2.57 m, to always-wet (347, 320)
- carved: source R60.475N144.775W (R60.475N144.775W 10/23) at (355, 316) dries in the wet_reference run: 7 cell(s) deepened to 3.78 m, to always-wet (348, 316)
- short channel: source R60.475N144.775W (R60.475N144.775W 10/23) at (355, 316): 0 of 2 cells
- carved: source R60.475N144.775W (R60.475N144.775W 11/23) at (355, 319) dries in the wet_reference run: 7 cell(s) deepened to 2.15 m, to always-wet (348, 319)
- carved: source R60.475N144.775W (R60.475N144.775W 12/23) at (356, 313) dries in the wet_reference run: 7 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- carved: source R60.475N144.775W (R60.475N144.775W 13/23) at (356, 317) dries in the wet_reference run: 7 cell(s) deepened to 2.16 m, to always-wet (349, 317)
- short channel: source R60.475N144.775W (R60.475N144.775W 13/23) at (356, 317): 0 of 2 cells
- carved: source R60.475N144.775W (R60.475N144.775W 14/23) at (356, 318) dries in the wet_reference run: 7 cell(s) deepened to 2.11 m, to always-wet (349, 318)
- carved: source R60.475N144.775W (R60.475N144.775W 15/23) at (357, 312) dries in the wet_reference run: 7 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- carved: source R60.475N144.775W (R60.475N144.775W 16/23) at (357, 313) dries in the wet_reference run: 8 cell(s) deepened to 2.67 m, to always-wet (350, 312)
- carved: source R60.475N144.775W (R60.475N144.775W 19/23) at (358, 307) dries in the wet_reference run: 5 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.475N144.775W (R60.475N144.775W 20/23) at (358, 308) dries in the wet_reference run: 6 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- carved: source R60.475N144.775W (R60.475N144.775W 21/23) at (358, 309) dries in the wet_reference run: 7 cell(s) deepened to 3.14 m, to always-wet (351, 309)
- carved: source R60.475N144.775W (R60.475N144.775W 22/23) at (358, 310) dries in the wet_reference run: 8 cell(s) deepened to 5.14 m, to always-wet (350, 310)
- carved: source R60.475N144.775W (R60.475N144.775W 23/23) at (358, 311) dries in the wet_reference run: 8 cell(s) deepened to 3.94 m, to always-wet (350, 311)
- carved: source R60.225N152.575W (R60.225N152.575W) at (346, 100) dries in the wet_reference run: 1 cell(s) deepened to 3.53 m, to always-wet (345, 100)
- carved: source R61.075N151.125W (R61.075N151.125W) at (394, 142) dries in the wet_reference run: 1 cell(s) deepened to 12.21 m, to always-wet (394, 143)
- carved: source R59.825N153.225W (R59.825N153.225W) at (325, 82) dries in the wet_reference run: 2 cell(s) deepened to 2.13 m, to always-wet (325, 84)
- carved: source R59.075N153.775W (R59.075N153.775W) at (283, 65) dries in the wet_reference run: 1 cell(s) deepened to 3.37 m, to always-wet (284, 65)
- carved: source R60.425N146.175W (R60.425N146.175W) at (358, 286) dries in the wet_reference run: 2 cell(s) deepened to 3.29 m, to always-wet (358, 288)
- carved: source R59.275N154.125W (R59.275N154.125W) at (294, 55) dries in the wet_reference run: 1 cell(s) deepened to 5.08 m, to always-wet (294, 56)
- carved: source R60.375N145.475W (R60.375N145.475W) at (358, 306) dries in the wet_reference run: 4 cell(s) deepened to 2.35 m, to always-wet (357, 303)
- short channel: source R60.375N145.475W (R60.375N145.475W) at (358, 306): 1 of 2 cells
- carved: source R61.225N149.875W (R61.225N149.875W) at (403, 178) dries in the wet_reference run: 1 cell(s) deepened to 6.51 m, to always-wet (403, 177)
- carved: source R60.975N151.625W (R60.975N151.625W) at (389, 127) dries in the wet_reference run: 5 cell(s) deepened to 9.63 m, to always-wet (386, 129)
- carved: source R60.125N144.225W (R60.125N144.225W) at (342, 343) dries in the wet_reference run: 3 cell(s) deepened to 2.84 m, to always-wet (339, 343)
- carved: source R60.975N149.475W (R60.975N149.475W) at (387, 190) dries in the wet_reference run: 7 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R58.075N154.725W (R58.075N154.725W) at (226, 38) dries in the wet_reference run: 1 cell(s) deepened to 6.18 m, to always-wet (225, 38)
- carved: source R59.375N154.125W (R59.375N154.125W) at (297, 58) dries in the wet_reference run: 1 cell(s) deepened to 3.40 m, to always-wet (296, 58)
- carved: source R60.925N150.175W (R60.925N150.175W) at (386, 169) dries in the wet_reference run: 3 cell(s) deepened to 8.65 m, to always-wet (389, 169)
- carved: source R61.425N149.475W (R61.425N149.475W) at (414, 189) dries in the wet_reference run: 2 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- short channel: source R59.525N150.325W (R59.525N150.325W) at (308, 165): 0 of 2 cells
- carved: source R60.725N151.925W (R60.725N151.925W) at (375, 118) dries in the wet_reference run: 4 cell(s) deepened to 9.88 m, to always-wet (371, 118)
- carved: source R60.525N145.925W (R60.525N145.925W) at (363, 293) dries in the wet_reference run: 7 cell(s) deepened to 2.92 m, to always-wet (358, 291)
- carved: source R59.025N153.725W (R59.025N153.725W) at (281, 67) dries in the wet_reference run: 2 cell(s) deepened to 5.06 m, to always-wet (281, 69)
- carved: source R58.225N152.775W (R58.225N152.775W) at (239, 93) dries in the wet_reference run: 1 cell(s) deepened to 3.43 m, to always-wet (239, 92)
- carved: source R60.925N149.625W (R60.925N149.625W) at (387, 185) dries in the wet_reference run: 2 cell(s) deepened to 2.32 m, to always-wet (388, 184)
- carved: source R60.525N152.275W (R60.525N152.275W) at (363, 109) dries in the wet_reference run: 1 cell(s) deepened to 9.06 m, to always-wet (363, 110)
- carved: source R57.725N153.175W (R57.725N153.175W) at (209, 82) dries in the wet_reference run: 2 cell(s) deepened to 8.57 m, to always-wet (211, 82)
- carved: source R58.325N152.725W (R58.325N152.725W) at (241, 94) dries in the wet_reference run: 1 cell(s) deepened to 5.16 m, to always-wet (242, 94)
- carved: source R60.775N151.075W (R60.775N151.075W) at (378, 143) dries in the wet_reference run: 1 cell(s) deepened to 5.99 m, to always-wet (379, 143)
- carved: source R61.375N149.875W (R61.375N149.875W) at (410, 178) dries in the wet_reference run: 1 cell(s) deepened to 4.09 m, to always-wet (410, 179)
- short channel: source R58.175N153.225W (R58.175N153.225W) at (233, 81): 1 of 2 cells
- carved: source R60.525N145.825W (R60.525N145.825W) at (363, 295) dries in the wet_reference run: 6 cell(s) deepened to 4.80 m, to always-wet (367, 297)
- carved: source R57.825N153.175W (R57.825N153.175W) at (213, 82) dries in the wet_reference run: 1 cell(s) deepened to 3.82 m, to always-wet (212, 82)
- carved: source R60.925N150.725W (R60.925N150.725W) at (386, 153) dries in the wet_reference run: 2 cell(s) deepened to 11.71 m, to always-wet (388, 153)
- carved: source R56.975N153.825W (R56.975N153.825W) at (166, 63) dries in the wet_reference run: 2 cell(s) deepened to 7.44 m, to always-wet (165, 62)
- carved: source R59.525N153.775W (R59.525N153.775W) at (308, 66) dries in the wet_reference run: 1 cell(s) deepened to 6.57 m, to always-wet (308, 67)
- carved: source R60.025N144.275W (R60.025N144.275W) at (334, 341) dries in the wet_reference run: 2 cell(s) deepened to 3.21 m, to always-wet (335, 340)
- short channel: source R60.025N144.275W (R60.025N144.275W) at (334, 341): 0 of 2 cells
- carved: source R59.425N151.425W (R59.425N151.425W) at (303, 133) dries in the wet_reference run: 1 cell(s) deepened to 4.77 m, to always-wet (303, 134)
- carved: source R60.375N146.025W (R60.375N146.025W) at (356, 287) dries in the wet_reference run: 2 cell(s) deepened to 6.19 m, to always-wet (354, 287)
- short channel: source R60.375N146.025W (R60.375N146.025W) at (356, 287): 1 of 2 cells
- carved: source R59.875N152.925W (R59.875N152.925W) at (327, 90) dries in the wet_reference run: 1 cell(s) deepened to 7.65 m, to always-wet (326, 90)
- short channel: source R57.625N153.825W (R57.625N153.825W) at (202, 63): 1 of 2 cells
- carved: source R59.925N152.725W (R59.925N152.725W) at (330, 96) dries in the wet_reference run: 1 cell(s) deepened to 5.19 m, to always-wet (330, 97)
- carved: source R59.375N153.975W (R59.375N153.975W) at (299, 59) dries in the wet_reference run: 1 cell(s) deepened to 2.84 m, to always-wet (299, 60)
- carved: source R60.175N148.425W (R60.175N148.425W) at (345, 221) dries in the wet_reference run: 1 cell(s) deepened to 7.11 m, to always-wet (346, 221)
- short channel: source R60.025N147.925W (R60.025N147.925W) at (336, 235): 1 of 2 cells
- carved: source R60.925N151.675W (R60.925N151.675W) at (386, 125) dries in the wet_reference run: 4 cell(s) deepened to 9.63 m, to always-wet (386, 129)
- carved: source R60.125N152.675W (R60.125N152.675W) at (342, 97) dries in the wet_reference run: 1 cell(s) deepened to 3.00 m, to always-wet (342, 98)
- short channel: source R60.775N148.375W (R60.775N148.375W) at (376, 220): 0 of 2 cells
- carved: source R60.975N151.525W (R60.975N151.525W) at (390, 130) dries in the wet_reference run: 3 cell(s) deepened to 8.46 m, to always-wet (387, 130)
- carved: source R59.725N153.275W (R59.725N153.275W) at (319, 76) dries in the wet_reference run: 6 cell(s) deepened to 3.21 m, to always-wet (314, 75)
- carved: source R61.275N150.325W (R61.275N150.325W) at (404, 165) dries in the wet_reference run: 3 cell(s) deepened to 7.48 m, to always-wet (401, 165)
- carved: source R59.625N153.725W (R59.625N153.725W) at (309, 68) dries in the wet_reference run: 1 cell(s) deepened to 4.56 m, to always-wet (308, 68)
- short channel: source R57.925N153.175W (R57.925N153.175W) at (219, 82): 1 of 2 cells
- short channel: source R60.675N148.125W (R60.675N148.125W) at (372, 229): 0 of 2 cells
- short channel: source R60.275N147.375W (R60.275N147.375W) at (349, 251): 0 of 2 cells
- carved: source R59.425N151.275W (R59.425N151.275W) at (303, 135) dries in the wet_reference run: 1 cell(s) deepened to 4.77 m, to always-wet (303, 134)
- carved: source R56.525N154.575W (R56.525N154.575W) at (141, 43) dries in the wet_reference run: 1 cell(s) deepened to 4.16 m, to always-wet (141, 44)
- short channel: source R60.725N148.225W (R60.725N148.225W) at (375, 226): 1 of 2 cells
- carved: source R59.225N151.575W (R59.225N151.575W) at (290, 129) dries in the wet_reference run: 1 cell(s) deepened to 6.43 m, to always-wet (289, 129)
- short channel: source R60.825N148.025W (R60.825N148.025W) at (379, 233): 0 of 2 cells
- short channel: source R60.575N148.125W (R60.575N148.125W) at (366, 229): 0 of 2 cells
- short channel: source R60.875N147.625W (R60.875N147.625W) at (383, 244): 0 of 2 cells
- carved: source R57.725N152.625W (R57.725N152.625W) at (208, 102) dries in the wet_reference run: 1 cell(s) deepened to 7.98 m, to always-wet (208, 103)
- short channel: source R60.325N148.125W (R60.325N148.125W) at (352, 229): 1 of 2 cells
- carved: source R59.425N153.775W (R59.425N153.775W) at (302, 65) dries in the wet_reference run: 1 cell(s) deepened to 7.81 m, to always-wet (301, 65)
- short channel: source R60.425N148.025W (R60.425N148.025W) at (357, 232): 1 of 2 cells
- carved: source R59.225N151.725W (R59.225N151.725W) at (290, 124) dries in the wet_reference run: 1 cell(s) deepened to 6.82 m, to always-wet (290, 123)
- carved: source R61.075N149.825W (R61.075N149.825W) at (393, 179) dries in the wet_reference run: 5 cell(s) deepened to 7.57 m, to always-wet (389, 178)
- short channel: source R59.925N149.625W (R59.925N149.625W) at (329, 185): 0 of 2 cells
- short channel: source R60.825N148.125W (R60.825N148.125W) at (380, 229): 1 of 2 cells
- carved: source R59.425N153.925W (R59.425N153.925W) at (301, 61) dries in the wet_reference run: 1 cell(s) deepened to 4.42 m, to always-wet (301, 62)
- short channel: source R59.325N150.925W (R59.325N150.925W) at (296, 148): 1 of 2 cells
- carved: source R57.525N152.925W (R57.525N152.925W) at (196, 90) dries in the wet_reference run: 1 cell(s) deepened to 5.36 m, to always-wet (196, 91)
- short channel: source R56.975N153.975W (R56.975N153.975W) at (166, 60): 0 of 2 cells
- carved: source R60.525N145.875W (R60.525N145.875W) at (363, 294) dries in the wet_reference run: 7 cell(s) deepened to 4.80 m, to always-wet (367, 297)
- short channel: source R60.525N145.875W (R60.525N145.875W) at (363, 294): 1 of 2 cells
- short channel: source R60.325N148.025W (R60.325N148.025W) at (352, 232): 0 of 2 cells
- short channel: source R60.575N145.975W (R60.575N145.975W) at (366, 292): 0 of 2 cells
- short channel: source R59.475N150.325W (R59.475N150.325W) at (306, 165): 0 of 2 cells
- short channel: source R61.025N148.075W (R61.025N148.075W) at (391, 231): 1 of 2 cells
- short channel: source R59.675N149.775W (R59.675N149.775W) at (318, 180): 1 of 2 cells
- short channel: source R60.575N148.075W (R60.575N148.075W) at (366, 230): 0 of 2 cells
- short channel: source R59.325N150.725W (R59.325N150.725W) at (296, 153): 0 of 2 cells
- carved: source R59.475N151.325W (R59.475N151.325W) at (304, 135) dries in the wet_reference run: 2 cell(s) deepened to 4.77 m, to always-wet (303, 134)
- carved: source R58.975N153.575W (R58.975N153.575W) at (278, 71) dries in the wet_reference run: 1 cell(s) deepened to 7.21 m, to always-wet (279, 71)
- short channel: source R60.925N147.675W (R60.925N147.675W) at (384, 241): 0 of 2 cells
- carved: source R61.025N151.475W (R61.025N151.475W) at (390, 132) dries in the wet_reference run: 2 cell(s) deepened to 10.01 m, to always-wet (388, 132)
- carved: source R61.425N149.525W (R61.425N149.525W) at (413, 188) dries in the wet_reference run: 2 cell(s) deepened to 2.17 m, to always-wet (414, 187)
- short channel: source R60.475N148.425W (R60.475N148.425W) at (362, 221): 0 of 2 cells
- carved: source R60.875N150.825W (R60.875N150.825W) at (384, 151) dries in the wet_reference run: 2 cell(s) deepened to 8.20 m, to always-wet (384, 149)
- short channel: source R60.675N147.425W (R60.675N147.425W) at (372, 249): 0 of 2 cells
- short channel: source R58.375N152.525W (R58.375N152.525W) at (244, 102): 0 of 2 cells
- short channel: source R60.125N147.975W (R60.125N147.975W) at (341, 233): 1 of 2 cells
- short channel: source R60.175N148.375W (R60.175N148.375W) at (343, 222): 0 of 2 cells
- carved: source R59.325N153.525W (R59.325N153.525W) at (297, 72) dries in the wet_reference run: 1 cell(s) deepened to 8.48 m, to always-wet (296, 72)
- short channel: source R60.975N147.425W (R60.975N147.425W) at (388, 249): 1 of 2 cells
- short channel: source R60.825N147.775W (R60.825N147.775W) at (380, 238): 0 of 2 cells
- short channel: source R60.125N148.225W (R60.125N148.225W) at (341, 225): 1 of 2 cells
- override R60.475N144.775W: delta: user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS
- override R61.275N150.575W: delta: user (2026-12-04): spread over a delta; 2 km 04a had S < 0 (to -4.15) with all 2,541 m3/s through one face. Span: GNIS delta islands Barrel 150.634W, Big 150.620W, Delta 150.552W and the mouth point 150.576W; Ivan River (150.734W) stays its own
- override R61.475N149.325W: mouths: two rivers with own mouths and gauges (GNIS mouths, USGS flows); winter: Knik gauge has no record (March and April), so Knik = GloFAS / 2
- override R60.675N148.475W: merge_into: shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)
- override R60.625N148.425W: merge_into: user (2026-12-10, November v2; March 2026-12-11): its channel opened dead-end 3.1 m cells (368, 220-221) next to (220, 370), where March and November 04b blew up (STEP2D); merged into the neighbour 2 cells south

## Inputs

| file | bytes | SHA-256 |
|---|---|---|
| `/workspaces/croco_pod/sims/gulf_2km_mar/00_grid_rest/croco_grd.nc` | 18057926 | `60f54a8196c36b5114bc6c0c8fb85ea14bd726046680d4ea298e8e0ceffb697d` |
| `/workspaces/croco_pod/sims/gulf_2km_mar/02_currents/croco_ini_mercator_Y2022M03.nc` | 127600594 | `32d061cf8f2168aea419a0ca562a83c154930ad2c566364c96e6d262a8f7bb13` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas/glofas_v4_winter_ALL.nc` | 2487365 | `ebdfccd76dbb1b5d7a34dbcb0295f57ddd8897e0791c002565d1faaac9f458c6` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc` | 21695538 | `d42e7b02ffcdf190e06de60b64e83b6d4640f3c1a3db570f6299efe463fa06f5` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc` | 86495717 | `e0a90c2f5bc43092241b122317412e6e64b791cba17f35b9b9e5e4ece89be198` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc` | 1511712 | `95ae8fbfd80b576dae05f730daffd1d24b51738ede6b40f20049a3f3071a7443` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-02-22_2022-04-08.json` | 23699 | `8f25946fab8391681015b58c70fdc1be7236f97055e744ec20e352d5f7dcc1dc` |
| `/workspaces/croco_pod/data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-02-22_2022-04-08.json` | 45929 | `282bcb1d6081cb6413dcf0ee23dca788ba0b5a21b0399925ba0982e2d3db2a99` |

## Config (`/workspaces/croco_pod/sims/gulf_2km_mar/04_rivers/rivers.toml`)

```toml
# croco-rivers config for gulf_2km_mar: copy of sims/gulf_2km_apr/04_rivers/rivers.toml for March 2022 (paths unchanged: same layout).
# v2 (2026-12-11): + merge of R60.625N148.425W (pocket blow-up fix, as November v2); v1 kept as rivers_v1.toml (sources_2022-03).
# Winter gauges as April (see ../NOTES.md): no Copper or Knik gauge (no March discharge; Knik mouth gets GloFAS / 2),
# temperature: Little Susitna for glacial and non-glacial (Matanuska no record; Willow Creek only to 03-30), as April.
grid = "../00_grid_rest/croco_grd.nc"
initial = "../02_currents/croco_ini_mercator_Y2022M03.nc"   # patched for new water cells
glofas = "../../../data/rivers/gulf_of_alaska/raw/glofas/glofas_v4_winter_ALL.nc"
ldd = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc"
uparea = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc"
glacier = "../../../data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc"
start = "2022-02-28"          # records from the day before the run
end = "2022-04-01"
select_period = ["2022-03-01", "2022-03-31"]   # mean flow used to rank rivers
share = 0.90
origin = "1900-01-01"
channel_cells = 2
channel_min_depth = 2.0       # m
extend_days = 2               # hold a gauge series' last value this many days past its end
wet_reference = "../03_atmosphere/03a_atmosphere/croco_surf.nc"   # gulf_2km_mar: hourly zeta of the 3-day no-river March run
carve_max_cells = 32           # gulf_2km: same distance as 4 km (16 cells x 4 km = 64 km)

# USGS gauges replacing GloFAS for the river each matches (NOTES.md decision 1).
# Knik and Matanuska match the same GloFAS end cell (added); the mouths override below splits them.
[[gauge]]
name = "Kenai"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-02-22_2022-04-08.json"
site = "15266300"
lat = 60.4775
lon = -151.0794
area_km2 = 5231.8

[[gauge]]
name = "Matanuska"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-02-22_2022-04-08.json"
site = "15284000"
lat = 61.6086
lon = -149.0731
area_km2 = 5335.4

[temperature]                 # NOTES.md decision 2
series = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-02-22_2022-04-08.json"
own = { "15266300" = 5231.8, "15290000" = 160.6 }   # site = area km2 (Matanuska 15284000 has no winter record)
glacial_site = "15290000"     # Little Susitna (Matanuska has no winter record)
non_glacial_site = "15290000" # Little Susitna (Willow Creek ends 03-30; kept as April)
glacial_fraction = 0.05
salinity = 0.0

[review]                      # extra zoom windows for the maps (the whole grid is always drawn)
zoom = [ { name = "Cook Inlet", lon = [-154.5, -149.0], lat = [59.0, 61.7] },
         { name = "Prince William Sound + Copper", lon = [-149.0, -144.0], lat = [59.7, 61.4] },
         { name = "Kodiak + Shelikof", lon = [-156.0, -151.5], lat = [56.5, 59.2] } ]
label_min_flow = 30           # m3/s: label sources at least this big on zooms

[[override]]
river = "R60.475N144.775W"    # Copper
delta = { lon = [-145.45, -144.90], lat = [60.25, 60.50] }
why = "user: evenly spread delta on the map (2026-12-02); span of the distributary mouths in GNIS"

[[override]]
river = "R61.475N149.325W"    # GloFAS joins the Knik and Matanuska
mouths = [ { name = "Knik", lat = 61.4708, lon = -149.4064, up_lat = 61.4256, up_lon = -148.6319 },
           { name = "Matanuska", lat = 61.4969, lon = -149.2697, up_lat = 61.7908, up_lon = -147.4853, gauge = "15284000" } ]
why = "two rivers with own mouths and gauges (GNIS mouths, USGS flows); winter: Knik gauge has no record (March and April), so Knik = GloFAS / 2"

[[override]]
river = "R60.675N148.475W"
merge_into = "R60.775N148.475W"
why = "shares its only land face with R60.775N148.475W (western Prince William Sound); user: merge (2026-12-02)"

[[override]]
river = "R61.275N150.575W"    # Susitna
delta = { lon = [-150.70, -150.48], lat = [61.15, 61.35] }
why = "user (2026-12-04): spread over a delta; 2 km 04a had S < 0 (to -4.15) with all 2,541 m3/s through one face. Span: GNIS delta islands Barrel 150.634W, Big 150.620W, Delta 150.552W and the mouth point 150.576W; Ivan River (150.734W) stays its own"

[[override]]
river = "R60.625N148.425W"
merge_into = "R60.575N148.425W"
why = "user (2026-12-10, November v2; March 2026-12-11): its channel opened dead-end 3.1 m cells (368, 220-221) next to (220, 370), where March and November 04b blew up (STEP2D); merged into the neighbour 2 cells south"
```
