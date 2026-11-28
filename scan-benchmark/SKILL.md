---
name: scan-benchmark
description: 같은 문서 사진에 DocRes와 DocTr의 기하 보정을 실행해 원본과 결과를 비교하고 처리 시간, 실패 사례, 선택적 한글 OCR 문자 오류율을 기록한다. 문서 스캔 모델 비교나 보정 전후 평가 요청에 사용한다.
---

# 문서 스캔 보정 비교

프로젝트에서 `DocRes/inference.py`, `DocTr/inference.py`, 입력 폴더(기본 후보 `comparison/input`)를 찾는다. 두 저장소의 공통 상위 폴더를 `--project`로 지정한다. 기존 파일을 덮어쓰지 않도록 실행마다 새 출력 폴더를 쓴다.

스킬 폴더의 `scripts/benchmark.py`를 Pillow가 있는 Python으로 실행한다. 모델 환경이 다르면 `--python`으로 추론용 Python 경로를 지정한다. 프로젝트에서 사용한 모델 버전과 가중치를 확인한다. DocRes는 `checkpoints/docres.pkl`, `data/MBD/checkpoint/mbd.pkl`이 필요하다. 프로젝트의 DocTr 실행기는 기하 보정만 수행할 때에도 `model_pretrained`의 seg.pth, geotr.pth, illtr.pth를 로드한다. 팀원의 모델 환경과 CPU/CUDA 지원 여부는 해당 체크아웃의 inference.py와 requirements.txt를 기준으로 확인한다.

```text
python <skill>/scripts/benchmark.py --project <project> --inputs <project>/comparison/input --out <project>/runs/trial-01
```

- 사진별로 EXIF 방향을 적용한 같은 RGB PNG를 두 모델에 전달한다. DocRes는 dewarping, DocTr은 geo 단계로 비교한다. 결과 크기는 CSV의 width, height로 확인한다.
- 한 모델만 요청하면 `--models DocRes` 또는 `--models DocTr`를 준다. 한국어 정답지가 있으면 `--truth <folder> --lang kor+eng`를 추가한다. 파일명은 확장자를 포함해 `photo1.jpg.txt`처럼 맞춘다. 이 모드에는 PATH에 등록된 Tesseract와 해당 언어 데이터가 필요하다.
- results.csv의 seconds는 사진마다 새 프로세스를 시작해 모델 로딩과 결과 저장까지 마친 시간이다. 모델 전용 추론 속도로 해석하지 않는다. 재현 보고에 모델 버전, 가중치 식별자, 장치와 스레드 설정을 함께 남긴다.
- CER은 NFC 정규화와 연속 공백 축약 후 문자 편집거리 / 정답 문자 수다. 값이 낮을수록 정답에 가깝다. 정답이 없거나 비었거나 OCR에 실패한 행은 결측으로 보고한다. 평균을 낼 때는 같은 사진에서 유효한 쌍의 개수를 명시한다.
- comparison.html에서 동일 사진의 원본과 두 출력을 연다. 페이지 가장자리 잘림, 휘어진 글줄, 작은 글씨나 표 선 손실을 원본 해상도로 확인하고 파일명을 근거로 남긴다. CER 개선과 육안 손상이 함께 나타나면 둘 다 기록한다.
- 실행이 일부 실패하면 results.csv의 status와 각 사진 폴더의 모델별 .log를 확인한다. 성공 수 / 시도 수, 비교 가능한 사진, 누락 원인을 함께 보고한다. 이전 실행의 이미지를 새 측정값과 섞지 않는다.
