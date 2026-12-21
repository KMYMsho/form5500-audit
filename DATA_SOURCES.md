# Public Data Sources & Verification Checksums

All empirical figures reported in `README.md` come from public US Department of Labor, Employee Benefits Security Administration (EBSA) Form 5500 FOIA datasets (`https://www.dol.gov/agencies/ebsa/about-ebsa/our-activities/public-disclosure/foia/form-5500-datasets`). No account or credentials are required.

The raw CSVs (~1.6 GB unzipped across 2024 Latest, 2024 All, and 2023 Latest) are omitted from git. Download and unzip them locally to reproduce the full run.

## 1. Form Year 2024 — "Latest" Accepted Filings

Base URL: `https://www.askebsa.dol.gov/FOIA%20Files/2024/Latest/`

| Archive | Bytes | SHA-256 | Unzipped Rows |
|---|---:|---|---:|
| `F_5500_2024_Latest.zip` | 28,768,822 | `dd2e819ea02498b5a24be13496ddd5ff9d20b1466174df6cb4dabc0fb5d69acd` | 227,233 |
| `F_SCH_H_2024_Latest.zip` | 15,201,377 | `60403c33e5ebb17271eadcf955c14f2784859ef9bda90625888eb5520c850c91` | 88,268 |
| `F_SCH_I_2024_Latest.zip` | 3,735,807 | `24b84842b0a8045ef77cac121d8f60a5e0f6c627bcc624b436a49b5e3b5b8b26` | 59,915 |
| `F_5500_SF_2024_Latest.zip` | 136,758,786 | `e8bfe63972693123a88d71792cba07055407a49d3082b884b7263240d249c048` | 801,289 |

## 2. Form Year 2024 — "All" Filings (Includes Error, Stopped & Replaced)

Base URL: `https://www.askebsa.dol.gov/FOIA%20Files/2024/All/`

| Archive | Bytes | SHA-256 | Unzipped Rows |
|---|---:|---|---:|
| `F_5500_2024_All.zip` | 30,752,609 | `ac5d3df7626b6d8ee06fe607ce25253ba390c408d8a7944825f67c9fd42f17c5` | 242,391 |
| `F_SCH_H_2024_All.zip` | 16,883,763 | `e5a6d7a080d6e7fe07f9bf41b97722c2d87a18e786ad474e9f3c25256db1d8f3` | 98,240 |
| `F_SCH_I_2024_All.zip` | 3,859,294 | `92d81e9920a3525c8fad5543fa3651838ec4e47c8baaf28a6de326090b024083` | 62,034 |
| `F_5500_SF_2024_All.zip` | 140,072,460 | `ad0735517afe12707144b8e5f66b1e7fa766359c2c5656e9d0e8a88a422ed9c6` | 819,659 |

## 3. Form Year 2023 — "Latest" Accepted Filings (Roll-Forward Baseline)

Base URL: `https://www.askebsa.dol.gov/FOIA%20Files/2023/Latest/`

| Archive | Bytes | SHA-256 | Unzipped Rows |
|---|---:|---|---:|
| `F_5500_2023_Latest.zip` | 29,398,988 | `c0f8ddc7910117996c9527693b129f4fa9dab5fa54a82e097e7367401fbd4cee` | 232,307 |
| `F_SCH_H_2023_Latest.zip` | 15,286,923 | `cb33ff73ed7f22bd051a8fb735d95f2edeae975b13933c33476215bbcdcd8811` | 89,068 |
| `F_SCH_I_2023_Latest.zip` | 3,832,597 | `a3e90cefd59669a158c9e6073f8482ddeea51d6ede901f3c5537fb61ff5055dc` | 61,694 |
| `F_5500_SF_2023_Latest.zip` | 131,238,115 | `f9a8f561f9971c6eb7ec6f09cc0e5398e744306432f6325e317a4148a84d1bd2` | 764,885 |

## Individual Filing PDF Verification

Flagged filings can be checked directly against the public EFAST2 PDF archive at `https://www.efast.dol.gov/5500Search/` (or `https://efast2-filings-public.s3.amazonaws.com/prd/<YYYY>/<MM>/<DD>/<ACK_ID>.pdf`).
