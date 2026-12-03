
### eval_task1  (mean image: recon_00001_adaptive_yfloor.tif ...; raw evidence movies: 4)

| set | K | hand ROIs covered | ROIs IoU >= 0.3 | hand-pixel cover | median best IoU | spans 2+ hand ROIs | extra | extra, ring contrast >= 1.2 | extra, >= 3 raw events | spiking-17 found |
|---|---|---|---|---|---|---|---|---|---|---|
| nmf_merged9 | 9 | 11 [0, 1, 2, 3, 5, 7, 8, 12, 14, 15, 16] | 8 | 0.61 | 0.25 | #3: [14, 15]; #5: [1, 2] | 0 | 0 | 0 | 5/8 [0, 5, 7, 8, 15] (IoU>=.3: 4) |
| volpy_demo | 1 | 1 [7] | 1 | 0.05 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| volpy_conf05 | 3 | 3 [7, 12, 16] | 3 | 0.17 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| cnmfe_union_rep1 | 251 | 1 [7] | 0 | 0.11 | 0.02 | - | 250 | 15 | 245 | 1/8 [7] (IoU>=.3: 0) |
| cnmfe_union_rep2 | 126 | 1 [7] | 0 | 0.06 | 0.00 | - | 125 | 5 | 122 | 1/8 [7] (IoU>=.3: 0) |
| cnmfe_union_rep3 | 47 | 1 [7] | 0 | 0.04 | 0.00 | - | 46 | 2 | 45 | 1/8 [7] (IoU>=.3: 0) |
| cnmfe_union_rep4 | 17 | 0 [] | 0 | 0.01 | 0.00 | - | 17 | 1 | 16 | 0/8 [] (IoU>=.3: 0) |
| cnmfe_allb_union_rep2 | 190 | 1 [7] | 0 | 0.13 | 0.06 | - | 188 | 12 | 183 | 1/8 [7] (IoU>=.3: 0) |

### eval_task2_volpy  (mean image: recon_00017_adaptive_yfloor.tif; raw evidence movies: 1)

| set | K | hand ROIs covered | ROIs IoU >= 0.3 | hand-pixel cover | median best IoU | spans 2+ hand ROIs | extra | extra, ring contrast >= 1.2 | extra, >= 3 raw events | spiking-17 found |
|---|---|---|---|---|---|---|---|---|---|---|
| raw_demo | 1 | 1 [7] | 1 | 0.05 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| hand19_rep4_demo | 1 | 1 [7] | 1 | 0.05 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| rc_k0_demo | 1 | 1 [7] | 1 | 0.05 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| raw_conf05 | 2 | 2 [7, 16] | 2 | 0.11 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| hand19_rep4_conf05 | 4 | 4 [7, 12, 14, 16] | 4 | 0.22 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |
| rc_k0_conf05 | 3 | 3 [7, 12, 16] | 3 | 0.16 | 0.00 | - | 0 | 0 | 0 | 1/8 [7] (IoU>=.3: 1) |

### eval_task2_cnmfe  (mean image: recon_00017_adaptive_yfloor.tif; raw evidence movies: 1)

| set | K | hand ROIs covered | ROIs IoU >= 0.3 | hand-pixel cover | median best IoU | spans 2+ hand ROIs | extra | extra, ring contrast >= 1.2 | extra, >= 3 raw events | spiking-17 found |
|---|---|---|---|---|---|---|---|---|---|---|
| raw_accB | 24 | 0 [] | 0 | 0.01 | 0.00 | - | 24 | 0 | 19 | 0/8 [] (IoU>=.3: 0) |
| hand19_rep4_accB | 74 | 0 [] | 0 | 0.00 | 0.00 | - | 74 | 5 | 37 | 0/8 [] (IoU>=.3: 0) |
| rc_k0_accB | 55 | 3 [1, 3, 7] | 0 | 0.08 | 0.01 | - | 52 | 3 | 10 | 1/8 [7] (IoU>=.3: 0) |
| raw_all | 59 | 0 [] | 0 | 0.03 | 0.00 | - | 59 | 1 | 49 | 0/8 [] (IoU>=.3: 0) |
| hand19_rep4_all | 82 | 1 [6] | 0 | 0.04 | 0.00 | - | 81 | 9 | 38 | 1/8 [6] (IoU>=.3: 0) |
| rc_k0_all | 59 | 3 [1, 3, 7] | 0 | 0.08 | 0.02 | - | 56 | 3 | 14 | 1/8 [7] (IoU>=.3: 0) |

### eval_task2_cnmfe_sens  (mean image: recon_00017_adaptive_yfloor.tif; raw evidence movies: 1)

| set | K | hand ROIs covered | ROIs IoU >= 0.3 | hand-pixel cover | median best IoU | spans 2+ hand ROIs | extra | extra, ring contrast >= 1.2 | extra, >= 3 raw events | spiking-17 found |
|---|---|---|---|---|---|---|---|---|---|---|
| raw_g5_nullmax | 12 | 0 [] | 0 | 0.01 | 0.00 | - | 12 | 0 | 10 | 0/8 [] (IoU>=.3: 0) |
| hand19_rep4_g5_nullmax | 0 | 0 [] | 0 | 0.00 | 0.00 | - | 0 | 0 | 0 | 0/8 [] (IoU>=.3: 0) |
| rc_k0_g5_nullmax | 0 | 0 [] | 0 | 0.00 | 0.00 | - | 0 | 0 | 0 | 0/8 [] (IoU>=.3: 0) |
| raw_g8 | 4 | 1 [7] | 1 | 0.02 | 0.00 | - | 3 | 0 | 2 | 1/8 [7] (IoU>=.3: 1) |
| hand19_rep4_g8 | 66 | 1 [16] | 1 | 0.03 | 0.00 | - | 65 | 11 | 36 | 0/8 [] (IoU>=.3: 0) |
| rc_k0_g8 | 52 | 3 [0, 1, 7] | 1 | 0.12 | 0.00 | - | 49 | 9 | 15 | 2/8 [0, 7] (IoU>=.3: 1) |

### eval_nmf_acq17  (mean image: recon_00017_adaptive_yfloor.tif; raw evidence movies: 1)

| set | K | hand ROIs covered | ROIs IoU >= 0.3 | hand-pixel cover | median best IoU | spans 2+ hand ROIs | extra | extra, ring contrast >= 1.2 | extra, >= 3 raw events | spiking-17 found |
|---|---|---|---|---|---|---|---|---|---|---|
| train_nmf_merged9 | 9 | 11 [0, 1, 2, 3, 5, 7, 8, 12, 14, 15, 16] | 8 | 0.61 | 0.25 | #3: [14, 15]; #5: [1, 2] | 0 | 0 | 0 | 5/8 [0, 5, 7, 8, 15] (IoU>=.3: 4) |
| raw_merged | 6 | 3 [7, 8, 15] | 3 | 0.12 | 0.00 | - | 2 | 2 | 2 | 3/8 [7, 8, 15] (IoU>=.3: 3) |
| hand19_rep4_merged | 12 | 9 [0, 4, 5, 6, 7, 8, 14, 15, 16] | 8 | 0.50 | 0.00 | #2: [14, 15] | 2 | 0 | 2 | 7/8 [0, 4, 5, 6, 7, 8, 15] (IoU>=.3: 7) |
| rc_k0_merged | 9 | 11 [0, 1, 2, 4, 5, 6, 7, 8, 13, 15, 16] | 5 | 0.53 | 0.08 | #0: [7, 13]; #4: [0, 1, 2, 4] | 2 | 0 | 2 | 7/8 [0, 4, 5, 6, 7, 8, 15] (IoU>=.3: 4) |
| raw_border | 13 | 5 [0, 6, 7, 8, 15] | 5 | 0.23 | 0.00 | - | 4 | 0 | 3 | 5/8 [0, 6, 7, 8, 15] (IoU>=.3: 5) |
| hand19_rep4_border | 16 | 8 [0, 4, 5, 6, 7, 8, 15, 16] | 8 | 0.47 | 0.00 | - | 4 | 1 | 2 | 7/8 [0, 4, 5, 6, 7, 8, 15] (IoU>=.3: 7) |
| rc_k0_border | 9 | 8 [0, 5, 6, 7, 8, 14, 15, 16] | 7 | 0.42 | 0.00 | - | 1 | 0 | 1 | 6/8 [0, 5, 6, 7, 8, 15] (IoU>=.3: 6) |
