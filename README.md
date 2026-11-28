# scan-benchmark-skill

같은 입력 사진과 조건으로 모델을 실행하고, 처리 시간·해상도·오류와 결과 이미지를 함께 정리합니다.

휴대폰으로 찍은 같은 문서 사진에서 DocRes와 DocTr의 기하 보정을 비교하는 Codex·Claude Code용 스킬이다. 모델 저장소와 가중치는 팀원 PC에 별도로 준비한다.

## 팀 프로젝트에 설치

이 저장소 안의 `scan-benchmark` 폴더 전체를 팀 프로젝트의 다음 위치로 복사한다. 업데이트할 때도 같은 폴더를 교체한다.

| 도구 | 복사할 위치 | 새 세션에서 실행할 예 |
| --- | --- | --- |
| Codex | `.agents/skills/scan-benchmark/` | `$scan-benchmark comparison/input 사진으로 두 모델을 비교해줘` |
| Claude Code | `.claude/skills/scan-benchmark/` | `/scan-benchmark comparison/input 사진으로 두 모델을 비교해줘` |

## 직접 실행

Python 3와 Pillow, 두 모델의 추론 환경을 준비한다. 예시는 두 모델 폴더와 comparison/input이 있는 프로젝트 루트에서 Codex용 위치에 설치한 경우다.

팀의 DocTr 체크아웃은 IllTr.py에서 `timm`도 가져온다. 프로젝트의 CPU 환경에서는 `timm==0.4.12`를 사용했다. 실행기는 DocTr 소스를 임시 폴더에 복사하고 GeoTr와 위치 인코딩에서 고정된 CUDA 텐서가 입력 장치를 따르게 한다. 이 조정은 프로젝트 원본이나 가중치를 수정하지 않는다.

```sh
python .agents/skills/scan-benchmark/scripts/benchmark.py --project . --inputs comparison/input --out runs/trial-01
```

결과는 runs/trial-01/comparison.html에서 열고, 시간과 오류는 results.csv에서 확인한다. OCR 옵션과 가중치 위치는 [스킬 사용 절차](scan-benchmark/SKILL.md)에 있다. runs/에는 원본 문서와 인식 텍스트도 저장된다.

## 참고한 도구

- [DocRes](https://github.com/ZZZHANG-jx/DocRes)와 [DocTr](https://github.com/fh2019ustc/DocTr)의 공개 추론 인터페이스를 호출한다.
- 스캔 결과의 시각 검토에는 [scan-to-vector-skill](https://github.com/3351666087/scan-to-vector-skill), OCR 단계 분리에는 [ocr-skill](https://github.com/hec-ovi/ocr-skill)의 접근을 참고했다. 이 스킬의 CER 평가는 로컬 Tesseract를 사용한다.
