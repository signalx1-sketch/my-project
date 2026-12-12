/**
 * 큰 파일(완성 영상)을 드라이브 '유튜브완성본'에 올리는 통로 (2026-12-12).
 * 드라이브 커넥터는 7MB 넘는 파일을 못 올린다. 이 웹 앱은 올릴 자리(resumable 업로드 주소)만 만들어 주고,
 * 영상 내용은 세션이 그 주소로 바로 보낸다 (scripts/drive_upload.py).
 *
 * 한 번만 설치 (원장님 구글 계정, 5분):
 *  1. script.google.com → 새 프로젝트 → 이 파일 내용을 통째로 붙여넣기 → 저장
 *  2. 위 함수 목록에서 setup 고르고 ▶ 실행 → 권한 허용 (내 드라이브 접근)
 *  3. 배포 → 새 배포 → 유형 '웹 앱' → 실행: 나 / 액세스: 모든 사용자 → 배포 → 웹 앱 URL 복사
 *  4. 내 드라이브에 '클로드_업로드주소' 라는 구글 문서를 만들고 그 URL만 붙여넣기 (채팅에 붙이지 않는다)
 * 웹 앱은 아래 FOLDERS 폴더에만 새 파일을 만들 수 있고 다른 파일은 읽거나 지우지 못한다.
 */
const FOLDERS = {
  '유튜브완성본': '11oW8OJLuc96IrPu5RXf4MlHfl0WAD08W',
};

function setup() {
  DriveApp.getFolderById(FOLDERS['유튜브완성본']).getName();  // 드라이브 권한 받기
  UrlFetchApp.fetch('https://www.googleapis.com/discovery/v1/apis/drive/v3/rest', {muteHttpExceptions: true});
}

function doPost(e) {
  const req = JSON.parse(e.postData.contents);
  const folder = FOLDERS[req.folder || '유튜브완성본'];
  if (!folder) return out({error: 'unknown folder'});
  const name = String(req.name || '').replace(/[\\/]/g, '_').slice(0, 200);
  const size = Number(req.size);
  if (!name || !(size > 0)) return out({error: 'name/size'});
  const mime = req.mimeType || 'video/mp4';
  const res = UrlFetchApp.fetch(
    'https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&supportsAllDrives=true', {
      method: 'post',
      contentType: 'application/json; charset=UTF-8',
      payload: JSON.stringify({name: name, parents: [folder], mimeType: mime}),
      headers: {
        Authorization: 'Bearer ' + ScriptApp.getOAuthToken(),
        'X-Upload-Content-Type': mime,
        'X-Upload-Content-Length': String(size),
      },
      muteHttpExceptions: true,
    });
  if (res.getResponseCode() !== 200) return out({error: res.getContentText()});
  const h = res.getHeaders();
  return out({uploadUrl: h['Location'] || h['location']});
}

function out(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
