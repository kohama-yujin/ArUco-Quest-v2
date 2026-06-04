# ArUco-Quest v2

## 概要
Meta Quest 3 上で ArUco マーカーによるトラッキングを行うプロジェクトです。  
ZED Mini を用いたステレオ RGB / 深度映像を Quest 上へ WebRTC でストリーミングし、立体視表示と深度オクルージョンを実現します。

### 関連プロジェクト

- [ArUco-Quest（オリジナル）](https://github.com/kohama-yujin/ArUco-Quest)

### v2の主な改善点

ArUco-Quest v2では以下の機能が追加されています

- 立体視表示（Stereo rendering）  
  Meta Quest 3上で両眼視差に対応し、より自然なMR表示を実現

- 深度オクルージョン（Depth Occlusion）  
  ZED Miniの深度情報を利用し、実物体と仮想物体の前後関係を正しく表現
  
## セットアップ

ZED-mini というステレオカメラを Meta Quest 3 の前面に固定してください。  
また、PC と Meta Quest 3 は必ず同じ Wi-Fi に接続してください。

## 使用機器

- PC
- Meta Quest 3
- ZED-mini

## バージョン

- Windows 11
- Python 3.13.2
- CUDA 12.8
- ZED_SDK_Windows_cuda12.8_tensorrt10.9_v5.0.3（または [ZED SDK 5.1](https://www.stereolabs.com/en-jp/developers/release) 相当）
- Unity Hub 3.13.0
- Unity 6（本リポジトリの `UnityProject` は 6000.3.8f1 で作成）
- MQDH（Meta Quest Developer Hub）

## 構成

| パス | 役割 |
|------|------|
| `ArUcoProject/` | Python 送信側（シグナリング、映像、カメラ pose） |
| `UnityProject/` | Quest 受信側（WebRTC、深度オクルージョン） |
| `shared/` | プロトコル定義（`definition.yaml`）とコード生成 |
| `APK/` | Quest 用ビルド出力（`.gitignore` で中身は除外、`ArUcoQuest.apk` のみ追跡可） |

## 環境構築

### 仮想環境の作成 & 有効化

リポジトリのルート（`ArUco-Quest`）で実行してください。

```powershell
cd ArUco-Quest
python -m venv AUQ_env
.\AUQ_env\Scripts\activate
```

> ```
> .\.AUQ_env\Scripts\activate : このシステムではスクリプトの実行が無効になっているため、ファイル \.venv\Scripts\Activate.ps1 を読み込むことができません。詳細については、「about_Execution_Policies」(https://go.microsoft.com/fwlink/?) を参照してください。
> 発生場所 行:1 文字:1
> + .\.venv\Scripts\activate
> + ~~~~~~~~~~~~~~~~~~~~~~~~
>     + CategoryInfo          : セキュリティ エラー: (: ) []、PSSecurityException
>     + FullyQualifiedErrorId : UnauthorizedAccess
> ```
>
> 上記のようなエラーが出た場合、PowerShell を管理者として実行し、以下を実行してください。
>
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```
>
> その後、再度以下を実行すると仮想環境を有効化できます。
>
> ```powershell
> .\venv\Scripts\activate
> ```

### ライブラリをインストール

```powershell
pip install -r requirements.txt
```

> `Installing collected packages: ~~` が表示されたあとラグがありますが、`(venv) PS C:\Users\~~>` になるまで待ってください。

ZED の Python API は後述の「ZED SDK のインストール」で `get_python_api.py` を実行して入れます（`requirements.txt` には含まれません）。

### CUDA のインストール

1. Visual Studio のインストール
    - [Visual Studio](https://visualstudio.microsoft.com/ja/downloads/) から `Community` 版をダウンロード
    - インストール時に「ワークロード」から `C++ によるデスクトップ開発` を選択
2. [CUDA Toolkit 12.8](https://developer.nvidia.com/cuda-12-8-0-download-archive?target_os=Windows&target_arch=x86_64&target_version=11&target_type=exe_local) を開き、`cuda_12.8.x_xxx.exe` をダウンロード
3. ダウンロードした `cuda_12.8.x_xxx.exe` を管理者権限で実行し、指示に従ってインストール
4. PC を再起動
5. 再起動後、以下を実行し、CUDA が認識されていれば成功

```powershell
nvidia-smi
```

### ZED SDK のインストール

1. [ZED SDK](https://www.stereolabs.com/en-jp/developers/release) を開き、`CUDA 12 - TensorRT 10` の `ZED SDK for Windows 10/11 5.1`（または上記バージョンに合うビルド）をダウンロード
2. ダウンロードした `~~.exe` を実行して SDK をインストールし、PC を再起動
3. 再起動後、仮想環境を有効化したうえで、以下を実行し Python API をインストール

```powershell
cd ArUcoProject\ZED_SDK
python get_python_api.py
```

### WebRTC 通信のポート開放

1. 「セキュリティが強化された Windows Defender ファイアウォール」を開く
2. 「受信の規則」を開き、右側ペインの「新しい規則」をクリック
3. 「ポート」を選択し「次へ」
4. 以下を個別に設定
    - 名前：シグナリング用（WebSocket）
        - 「TCP」を選択し、特定のローカルポートに `8080` と入力して「次へ」
    - 名前：WebRTC 用
        - 「UDP」を選択し、特定のローカルポートに `1024-65535` と入力して「次へ」
5. 「接続を許可する」を選択して「次へ」
6. 「プライベート」のみを選択して「次へ」
7. 設定した名前を入力

シグナリングサーバーは `ArUcoProject` の `app.py` 起動時に `0.0.0.0:8080` で待ち受けます。

### Unity のインストール

1. [Unity をダウンロード](https://unity.com/ja/download) を開き、ダウンロード
2. Unity Hub をインストール
3. Unity Hub を開き、`Projects > Add > Add project from disk` で、このリポジトリの `UnityProject` フォルダを追加
4. プロジェクトを開くときは `ProjectSettings/ProjectVersion.txt` に記載のエディタ版（6000.3.8f1）をインストール

### MQDH のインストール

1. [MQDH のダウンロード](https://developers.meta.com/horizon/downloads/package/oculus-developer-hub-win/?locale=ja_JP) を開き、ダウンロード
2. 解凍し、インストール

## テスト（Unity エディタ）

### シグナリングサーバーを起動

```powershell
cd ArUcoProject
python app.py
```

`Launch the signaling server...` と出力された状態で待機してください。

### AR 開始（エディタ再生）

1. Unity Hub を開き、`UnityProject` を開く
2. `Assets/Scenes/SampleScene.unity` を開く
3. `Hierarchy` から `SystemBootstrap` を選択
4. `Inspector` で以下を設定
    - **Signaling IP**
        - 送信 PC の IPv4 アドレス（同一 PC で試す場合は `127.0.0.1` でも可）
    - **Target Camera**
        - `XRRig > CameraOffset > MainCamera` をドラッグ & ドロップ
    - **Background Quad**
        - `BackgroundQuad` をドラッグ & ドロップ
    - **Quad Z**（カメラから映像までの距離）
        - `2` 前後（任意）
5. 再生ボタン（▶）で起動

シーンには `Target Camera` と `Background Quad` が既に割り当てられている場合があります。そのときは **Signaling IP** のみ変更すれば足ります。

## 実行（Meta Quest 3）

### アプリ（apk ファイル）を作成

1. Unity Hub を開き、`UnityProject` を開く
2. `File > Build Profiles` を開き、`Platforms` の `Android` を選択
3. 右下の `Switch Platform` をクリック
4. 終わり次第、右下の `Build` をクリックし、リポジトリの `APK` フォルダに apk を出力（例：`ArUcoQuest.apk`）

### アプリ（apk ファイル）を Meta Quest 3 にインストール

1. MQDH を開き、`Device manager` で Meta Quest 3 が `Active` となっていることを確認
2. `Apps` の `Add Build` で先ほど作成した apk を選択

### シグナリングサーバーを起動

```powershell
cd ArUcoProject
python app.py
```

`Launch the signaling server...` と出力された状態で待機してください。

### AR 開始（Quest 実機）

1. ビルド前に `SystemBootstrap` の **Signaling IP** を送信 PC の IPv4 に設定してから apk をビルドするか、設定をシーンに保存したうえでビルドしてください
2. Meta Quest 3 を装着
3. MQDH の `Apps` から、アプリ右側の「…」を選び `Launch App` で起動

## プロトコル変更

1. `shared/definition.yaml` を編集
2. リポジトリルートで以下を実行

```powershell
python shared/generate.py
```

3. 生成された `ArUcoProject/shared/generated/protocol_constants.py` と `UnityProject/Assets/Scripts/Generated/ProtocolConstants.cs` をコミット

## 前提・依存

- ZED SDK（Python API / `pyzed`）
- Python: aiortc, websockets, opencv-contrib-python, numpy, scipy, numba など（`requirements.txt` 参照）
- Unity: com.unity.webrtc, OpenXR / Oculus XR

## ArUco マーカー

印刷用シートは `ArUcoProject/assets/marker_sheet/` にあります。生成する場合:

```powershell
cd ArUcoProject\assets\marker_sheet
python generate_marker_sheet.py
```
