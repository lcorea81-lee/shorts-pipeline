@echo off
chcp 65001 >nul
setlocal

:: 에피소드 인자 확인 (미입력 시 기본값 ep001)
set EP=%1
if "%EP%"=="" set EP=ep001

echo ==========================================
echo  [%EP%] 쇼츠 자동화 파이프라인 시작 (Nano Banana 3)
echo ==========================================

:: engine 폴더로 이동
pushd "%~dp0engine"

echo.
echo [0/3] 나노바나나 3 9:16 배경 이미지 생성 중...
python scripts\generate_nb3.py %EP%

echo.
echo [1/3] TTS 음성 생성 및 storyboard.json 길이 동기화...
python scripts\tts_merge.py %EP%
if errorlevel 1 (
    echo [오류] 1단계 TTS 생성 실패. 중단합니다.
    popd
    exit /b 1
)

echo.
echo [2/3] Remotion 9:16 영상 렌더링 중...
call npx remotion render src/index.ts ShortsComp "../episodes/%EP%/output/video.mp4" --props="../episodes/%EP%/storyboard.json" --public-dir="../episodes" --concurrency=4
if errorlevel 1 (
    echo [오류] 2단계 Remotion 렌더링 실패. 중단합니다.
    popd
    exit /b 1
)

echo.
echo [3/3] FFmpeg 최종 오디오 및 BGM 합성 중...
python scripts\tts_merge.py %EP%
if errorlevel 1 (
    echo [오류] 3단계 최종 합성 실패. 중단합니다.
    popd
    exit /b 1
)

popd

echo.
echo [GitHub] 변경 사항 커밋 및 푸시...
pushd "%~dp0"
git add -A
:: 변경 없으면 커밋/푸시 생략; 푸시 실패해도 빌드는 성공 처리
git diff --cached --quiet || (git commit -q -m "%EP% 빌드" && (git push -q || echo [경고] GitHub 푸시 실패. 나중에 git push 하세요.))
popd

echo.
echo ==========================================
echo  [완료] episodes\%EP%\output\final.mp4
echo ==========================================
endlocal