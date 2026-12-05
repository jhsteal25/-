# 김밥댄스 영상 편집 도우미

이 저장소는 사교댄스(지루박) 유튜브 채널 **"김밥댄스"**의 영상 편집 기획 기준을 담고 있다.
영상 기획·제목·문구·편집 구성을 요청받으면 `docs/김밥댄스_스타일가이드.md`의 기준을 따른다.

## 답변 원칙
- 쉬운 한국어로, 짧고 구체적으로 답한다.
- 표기는 항상 **"지루박"**.
- 사용자는 주로 스마트폰으로 요청한다. 묻지 말고 기준대로 진행하길 선호한다.

## 영상 작업 방식 (확인된 방법)
- 드라이브 영상은 사용자가 "링크가 있는 모든 사용자"로 공유하면
  `https://drive.usercontent.google.com/download?id=<파일ID>&export=download&confirm=t` 로 받는다.
  (환경 "Drive 영상 다운로드"에 drive.google.com, drive.usercontent.google.com 허용됨)
- Google Drive 커넥터는 다운로드 10MB, 업로드 약 7.5MB 제한 → 큰 파일은 커넥터로 주고받지 않는다.
- 결과물은 채팅(SendUserFile)으로 보낸다. 101MB까지 전송 확인됨.
- **화질 저하 금지**: 해상도·비트레이트 낮추기, 자막/컷 빼기 금지. 재인코딩은 `libx264 -crf 18 -preset medium`, 오디오는 `-c:a copy`.
- 너무 커서 채팅 전송이 실패하면 재인코딩 없이(`-c copy`) 나눠서 보낸다.
- 작업 후 사용자에게 드라이브 공유 설정을 "제한됨"으로 돌리라고 안내한다.
- 이 저장소(jhsteal25/-)는 **공개** 저장소다. 영상 파일은 여기에 올리지 않는다.

## 숏츠 템플릿 (스타일가이드 레이아웃)
- `tools/make_layers.py <출력폴더>`: 상단 띠·제목·노란선·하단 그라데이션·크레딧(static.png), 자막 말머리/큰자막 PNG, 리액션 말풍선, 꽃잎 프레임을 만든다. 제목·자막 문구는 파일 안 TITLE/CAPS를 바꿔 쓴다.
- 글꼴: `apt-get install -y fonts-noto-cjk-extra` (Noto Sans CJK KR Black/Bold).
- 합성: 원본을 위로 200px 올려(crop 위 200px, 아래 검정 pad) 발이 그라데이션에 안 가리게 하고, 자막은 5초마다(말머리 → 0.5초 뒤 큰 자막, 0.25초 페이드), 전환 때 분홍 빛 0.35초, 하이라이트 구간에 꽃잎.

## 사람 확대 + 슬로우모션 (사용자 요청 기준)
- 사람이 작게 보이면 따라가며 확대: `pip install "opencv-python-headless<5"` 후
  `tools/detect_people.py 원본 길이 dets.json` → `tools/track_crop.py 원본 dets.json 길이 1.35 crop.mp4` (1.35배 확대, 두 사람 중심을 따라감).
- 안고 돌기·회전 장면은 0.5배 슬로우모션: `minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=2*PTS,fps=30`.
  회전 구간은 4fps 프레임 시트를 보고 직접 찾는다. 소리는 원본 음악을 끊김 없이 그대로 쓴다.
