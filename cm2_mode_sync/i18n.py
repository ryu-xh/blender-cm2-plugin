# 영어 -> (한국어, 일본어)
_MESSAGES = {
    "Connect to Input": ("Input 연결", "Input に接続"),
    "Re-sync Layer": ("레이어 재조정", "レイヤーを再同期"),
    "Clear Credentials": ("연결 이력 제거", "認証情報を削除"),
    "Capture Current Layer": ("현재 레이어 담기", "現在のレイヤーを取得"),
    "Reload Profile": ("프로필 새로고침", "プロファイルを再読み込み"),

    "Connect to the Input app, requesting authorization if there's no saved credential":
        ("Input 앱에 연결하고, 승인 정보가 없으면 승인을 요청합니다",
         "Input アプリに接続し、認証情報がなければ承認を要求します"),
    "Re-send the layer for the current Blender mode":
        ("현재 블렌더 모드에 맞는 레이어를 다시 보냅니다",
         "現在の Blender モードに対応するレイヤーを再送信します"),
    "Delete the saved Input authorization":
        ("저장된 Input 승인 정보를 삭제합니다",
         "保存された Input の認証情報を削除します"),
    "Capture the layer the pad is currently on into this field (must be connected)":
        ("지금 패드가 있는 레이어 번호를 이 칸에 담습니다 (연결돼 있어야 함)",
         "現在パッドが表示しているレイヤーをこの欄に取り込みます（接続が必要）"),
    "Re-read layer names from Input storage or the selected JSON":
        ("Input 저장소/지정 JSON에서 레이어 이름을 다시 읽습니다",
         "Input のストレージまたは指定した JSON からレイヤー名を再読み込みします"),

    "Auto-switch": ("자동 전환", "自動切り替え"),
    "Profile": ("프로필", "プロファイル"),
    "Object Mode": ("오브젝트 모드", "オブジェクトモード"),
    "Edit Mode": ("에디트 모드", "編集モード"),
    "Sculpt Mode": ("스컬프트 모드", "スカルプトモード"),
    "Profile JSON (fallback)": ("프로필 JSON (자동 실패 시)", "プロファイル JSON（自動取得失敗時）"),
    "Verbose Log": ("상세 로그", "詳細ログ"),

    "Switch the CM-2 layer automatically when the Blender mode changes":
        ("블렌더 모드가 바뀌면 CM-2 레이어를 자동으로 전환",
         "Blender のモードが変わると CM-2 のレイヤーを自動で切り替えます"),
    "Which CM-2 profile the add-on controls. Leave as-is if you have only one; "
    "change it only when you use multiple profiles in Input":
        ("애드온이 조작할 CM-2 프로필. 프로필이 하나면 그대로 두세요. "
         "Input에서 프로필을 여러 개 쓸 때만 바꿉니다",
         "アドオンが操作する CM-2 プロファイル。1 つだけならそのままに。"
         "Input で複数のプロファイルを使う場合のみ変更します"),
    "When layer names can't be detected automatically, point this to an exported profile JSON":
        ("레이어 이름 자동 인식이 안 될 때, 내보낸 프로필 JSON 경로를 지정",
         "レイヤー名を自動認識できないとき、書き出したプロファイル JSON のパスを指定します"),
    "Print detailed logs to the system console (for debugging)":
        ("시스템 콘솔에 자세한 로그를 출력 (디버깅용)",
         "システムコンソールに詳細なログを出力します（デバッグ用）"),

    "Status": ("상태", "状態"),

    "Off": ("꺼짐", "オフ"),
    "Connecting": ("연결 중", "接続中"),
    "Authorization needed": ("승인 필요", "承認が必要"),
    "Waiting for approval": ("승인 대기", "承認待ち"),
    "Connected": ("연결됨", "接続済み"),
    "No device": ("기기 없음", "デバイスなし"),
    "Error": ("오류", "エラー"),

    "Trying to connect to Input. When the approval dialog appears, click Allow.":
        ("Input에 연결을 시도합니다. 승인 창이 뜨면 '허용'을 누르세요.",
         "Input への接続を試みます。承認ダイアログが表示されたら「許可」を押してください。"),
    "Cleared CM-2 credentials.":
        ("CM-2 승인 정보를 지웠습니다.", "CM-2 の認証情報を削除しました。"),
    "Connect with 'Connect to Input' first.":
        ("먼저 'Input 연결'을 눌러 연결하세요.", "先に「Input に接続」で接続してください。"),
    "Reading the current layer...":
        ("현재 레이어를 읽어 담는 중...", "現在のレイヤーを読み取っています..."),
    "Refreshed list from layer names":
        ("레이어 이름 기준으로 목록 새로고침", "レイヤー名を基準に一覧を更新しました"),
    "Refreshed list with layer numbers":
        ("레이어 번호 기준으로 목록 새로고침", "レイヤー番号を基準に一覧を更新しました"),

    "Press 'Connect to Input' to authorize":
        ("승인 필요: 'Input 연결'을 누르세요", "「Input に接続」を押して承認してください"),
    "Connecting to Input": ("Input 연결 중", "Input に接続中"),
    "Not connected - is Input running?":
        ("연결 안 됨 - Input이 켜져 있는지 확인", "未接続 - Input が起動しているか確認"),
    "Approve in the Input app":
        ("Input 앱에서 '허용'을 눌러주세요", "Input アプリで「許可」を押してください"),
    "Authorization denied": ("승인 거부/실패", "承認が拒否されました"),
    "Authorization timed out": ("승인 시간 초과", "承認がタイムアウトしました"),
    "Bad authorization response": ("승인 응답이 비정상", "承認応答が不正です"),
    "CM-2 not found": ("CM-2를 찾지 못함", "CM-2 が見つかりません"),
    "Layer %s": ("레이어 %s", "レイヤー %s"),
    "Layer %s switch failed: %s":
        ("레이어 %s 전환 실패: %s", "レイヤー %s の切り替えに失敗: %s"),
    "Saved authorization expired; please authorize again":
        ("저장된 승인 만료, 다시 승인 필요", "保存された承認の有効期限切れ、再承認が必要です"),
    "Authorization rejected; please authorize again":
        ("승인 거부됨, 다시 승인 필요", "承認が拒否されました、再承認が必要です"),
    "Credentials cleared": ("승인 정보 지움", "認証情報を削除しました"),

    "Do nothing": ("아무것도 하지 않기", "何もしない"),
    "Don't change the layer in Sculpt mode":
        ("스컬프트 모드에서는 레이어를 바꾸지 않음", "スカルプトモードではレイヤーを変更しません"),
    "Layer %d": ("레이어 %d", "レイヤー %d"),
    "Profile %d": ("프로필 %d", "プロファイル %d"),
}

_CONTEXTS = ("*", "Operator")


def _build():
    out = {"ko_KR": {}, "ja_JP": {}}
    for src, (ko, ja) in _MESSAGES.items():
        for ctx in _CONTEXTS:
            out["ko_KR"][(ctx, src)] = ko
            out["ja_JP"][(ctx, src)] = ja
    return out


translations = _build()


def register():
    import bpy
    try:
        bpy.app.translations.register(__package__, translations)
    except Exception:
        pass


def unregister():
    import bpy
    try:
        bpy.app.translations.unregister(__package__)
    except Exception:
        pass
