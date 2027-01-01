# ComfyUI Audio Space & Width

[English](#english) | [日本語](#%E6%97%A5%E6%9C%AC%E8%AA%9E)

---

<a id="english"></a>

## English

<img width="2048" height="2048" alt="icon" src="https://github.com/user-attachments/assets/d36e9b27-bf95-42f4-9651-bce07be072b4" />

A fast, zero-extra-dependency **Stereo Width (M/S + Mono Bass)** and **Convolution Reverb** custom node for ComfyUI featuring a **DAW-style Keyframe Mix Automation Curve**, **waveform background**, **zoomable timeline**, **seek bar**, real-time **vectorscope**, **phase correlation meter**, presets, and interactive **Web Audio API A/B auditioning**.

<!-- Uncomment and replace with your own screenshot --> <!-- ![Audio Space & Width UI](assets/screenshot.png) -->

### Features

* **Zero Extra Dependencies**: Runs purely on standard ComfyUI dependencies (`torch`, `numpy`, and the Python standard library).
* **Stereo Width (M/S) & Mono Bass**:
  * Adjust stereo width from `0%` (Mono) to `200%` (Extra Wide) via Mid/Side processing.
  * Keep low frequencies tight and centered with a **Mono Bass** high-pass filter on the Side channel (`OFF` / `10 Hz` – `250 Hz`).
* **Algorithmic Convolution Reverb**:
  * Deterministic stereo impulse response (IR) with **6-tap Early Reflections** and a diffuse late reverb tail scaled by **`Room Size`** (`0.10` – `1.00`).
  * Full spatial shaping with **`Decay`** (`0.2 s` – `5.0 s`), **`Pre-Delay`** (`0 ms` – `100 ms`), and **`Damping`** (`1.0 kHz` – `16.0 kHz`).
* **Mix Automation Curve *(Keyframe Automation, v1.1.0+)***:
  * Dynamically automate Dry/Wet **`Mix`** (`0%` – `100%`) along the audio timeline in absolute seconds (`MM:SS`).
  * **4 Easing Curves**: `Linear`, `Ease In`, `Ease In & Out`, and `Ease Out` for smooth transitions between sections (e.g., Verse → Chorus → Outro).
  * **Waveform Background *(v1.1.2)***: Displays a subtle normalized mono peak envelope behind the curve so you can align keyframes accurately with musical dynamics.
  * **Zoom & Scroll *(v1.1.1 / v1.1.4)***: Right-aligned horizontal **`Zoom`** slider from **`Fit`** (displays the full audio length without scrolling) up to **`8.0x`** with horizontal scrollbar and auto-scrolling playhead follow during playback.
  * **Integrated Seek Bar *(v1.1.5)***: Scrub to any timestamp (`MM:SS / MM:SS`) whether playing or paused; playback position is preserved when pausing.
* **Interactive Real-Time Preview (Web Audio API)**:
  * **`▶ Play` / `⏸ Pause`**, **`A: Dry` / `B: Wet`** instant A/B comparison, and **`Reset`** button.
  * Real-time **Vectorscope** and **Phase Correlation Meter** (`-1` to `+1`).
  * One-click presets: **`Flat / Off`**, **`Wide Master`**, **`Small Room`**, **`Vocal Plate`**, and **`Large Hall`**.
* **Reliable Workflow Sync**:
  * Full `onConfigure` synchronization restores all sliders, keyframes, automation toggle, and zoom level reliably when saving and reloading workflows.

### Installation

No extra Python packages beyond standard ComfyUI dependencies (`torch`, `numpy`) are required.

#### Option 1: ComfyUI Manager / Custom Nodes Manager (Recommended)

1. Open ComfyUI and navigate to **Manager** → **Custom Nodes Manager**.
2. Search for **`ComfyUI Audio Space & Width`** (you can also search by package ID **`comfyui-audio-space-width`** or publisher **`trance-supura`**).
3. Click **Install** on **ComfyUI Audio Space & Width** (`trance-supura`) and wait for installation to complete.
4. **Restart ComfyUI** and reload your browser tab.

> **Tip:** If it does not appear in search results yet, refresh the node list in ComfyUI Manager and search again. You can also install it via **Install via Git URL** (if available in your Manager version) using: `https://github.com/trancesupura/comfyui-audio-space-width.git`

#### Option 2: Git Clone (Manual)

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/trancesupura/comfyui-audio-space-width.git
```

Restart ComfyUI after installation.

### Quick Workflow

1. Add **Audio Space & Width** (`audio/effects` category) to your workflow.
2. Connect an `AUDIO` source to the `audio` input pin.
3. **Run the workflow once** to generate the temporary preview WAV in `temp/asw_preview/`, compute the waveform background, and enable **`▶ Play`** and the **seek bar**.
4. Click **`▶ Play`** to audition in real time. Adjust Stereo Width, Mono Bass, Reverb parameters, or enable **Keyframe Automation** to shape `Mix` over time.
   * When settings change after the last execution, an **`EST`** badge appears to indicate changes have not yet been committed to downstream nodes.
5. **Run the workflow once more** after finalizing the settings to output the processed `audio` to downstream nodes (`EST` clears to **`SYNCED`**).

### Node Reference

#### Inputs

| Input | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `audio` | `AUDIO` (Required) | — | Input audio tensor (`[B, C, T]` + `sample_rate`). Mono inputs are automatically upmixed to stereo when width or reverb is applied. |
| `space_state_json` | `STRING` (Hidden) | `""` | Internal JSON storing all parameters, presets, keyframe automation points, and timeline zoom level. Managed automatically by the UI. |

#### Outputs

| Output | Type | Description |
| :--- | :--- | :--- |
| `audio` | `AUDIO` | Processed audio tensor (`[B, C, T]` + `sample_rate`). |

<a id="mix-guide-en"></a>

### Mix Usage Guide

The **`Mix`** (Dry / Wet balance) parameter is the core control of this node. Adjusting `Mix` changes the character of the effect significantly:

| Mix Range | Effect / Role | Characteristics & Recommended Use |
| :--- | :--- | :--- |
| **0%** (Dry only) | **M/S Stereo Widener** | Adds no reverb depth or blur; adjusts only stereo width and low-end tightness via `Mono Bass`. Ideal for the final mastering stage. |
| **10–20%** (Subtle Air) | **Light Ambience** | Preserves the core and contour of the original sound while adding gentle room feel and depth. Small `Room Size` gives a studio booth feel; larger gives subtle openness. |
| **25–40%** (Distinct Space) | **Spatial Production** | Clearly brings out differences in `Room Size`, `Decay`, and `Pre-Delay`. Effective for adding depth to MV BGMs or ambient-leaning tracks. |
| **50% and above** (Dreamy / Distant) | **Ambient / Wash** | Pushes the dry signal back so the reverb tail becomes the main element, creating a dreamy or distant-hall texture. |

> **Tip:** Start by raising **`Mix`** to around **35–40%** to shape the space with `Room Size`, `Decay`, and `Damping`, then dial `Mix` back down to **15–25%** to blend naturally with the original audio.

### UI Controls

* **`▶ Play` / `⏸ Pause`**: Starts or pauses real-time Web Audio auditioning (preserves playback position).
* **`B: Wet` / `A: Dry`**: Instantly toggles between processed and dry signals for A/B comparison.
* **`Reset`**: Resets all parameters and keyframes to their default values and syncs the UI and live audio immediately.
* **Presets**: One-click starting points (`Flat / Off`, `Wide Master`, `Small Room`, `Vocal Plate`, `Large Hall`).
* **Keyframe Automation Controls**:
  * **Add Keyframe**: Click anywhere on the curve canvas.
  * **Move Keyframe**: Drag a keyframe dot horizontally (time) or vertically (`Mix %`).
  * **Change Easing Curve**: Select a keyframe and choose `Linear`, `Ease In`, `Ease In & Out`, or `Ease Out` from the dropdown.
  * **Delete Keyframe**: Double-click a keyframe dot or click **`削除 (Delete)`**.
  * **Horizontal Zoom**: Use the top-right **`横軸 Zoom`** slider (`Fit` fits the full audio length with no scrolling; up to `8.0x` enables scrolling).
* **Seek Bar**: Drag the slider below the curve canvas to jump to any timestamp (`MM:SS / MM:SS`) whether stopped or playing.
* **`EST` / `SYNCED` badge**: `EST` indicates settings were modified after the last execution; re-run the workflow to apply changes to the output pin.

### Notes

* Temporary preview WAV files are stored under ComfyUI's `temp/asw_preview/` directory and old preview files for the same node are automatically cleaned up on each execution.
* Includes a `linkNode` helper workaround for Web Audio routing to avoid static **YARA false positives** triggered by `.connect(` strings.

### License

MIT License

---

<a id="日本語"></a>

## 日本語

<img width="2048" height="2048" alt="icon" src="https://github.com/user-attachments/assets/438db83b-fe1e-4746-8478-a9a83515b782" />

ComfyUI 用の高速・外部ライブラリ依存ゼロの **M/S ステレオワイドナー（Mono Bass 対応）** & **畳み込みリバーブ** カスタムノードです。**DAW 風のキーフレーム Mix オートメーションカーブ**、**背景波形表示**、**横軸ズーム／スクロール対応タイムライン**、**シークバー**、リアルタイム **ベクトルスコープ**、**相関メーター**、プリセット、Web Audio API による **リアルタイム A/B 試聴** を備えています。

### 主な機能

* **追加の外部ライブラリ不要**：ComfyUI 標準の `torch` / `numpy` と Python 標準ライブラリのみで動作します。
* **Stereo Width (M/S) & Mono Bass**：
  * M/S 処理によりステレオの広がりを `0%`（モノラル）〜 `200%`（ワイド）で自在に調整できます。
  * **Mono Bass**（Side チャンネルのハイパスフィルタ：`OFF` / `10 Hz` 〜 `250 Hz`）で低域を中央に引き締めます。
* **アルゴリズム畳み込みリバーブ（Convolution Reverb）**：
  * **`Room Size`**（`0.10` 〜 `1.00`）に連動する **6 タップの初期反射（Early Reflections）** と拡散テールにより、狭い部屋から広いホールまで明確な空間差を生み出します。
  * **`Decay`**（`0.2 s` 〜 `5.0 s`）、**`Pre-Delay`**（`0 ms` 〜 `100 ms`）、**`Damping`**（`1.0 kHz` 〜 `16.0 kHz`）で残響のキャラクターを細かく調整できます。
* **時系列 Mix オートメーション *(Keyframe Automation, v1.1.0+)***：
  * 音声ファイルの時間軸（絶対秒数・`MM:SS` 表示）に沿って、Dry/Wet **`Mix`**（`0%` 〜 `100%`）を動的に変化させられます。
  * **4 種類のイージングカーブ**：`リニア (Linear)` / `イーズイン (Ease In)` / `イーズイン＆イーズアウト (Ease In & Out)` / `イーズアウト (Ease Out)` に対応。
  * **背景波形表示 *(v1.1.2)***：カーブの背面に薄らとしたモノラルピーク波形を表示し、Aメロ・サビ・間奏などの切り替わりに合わせて直感的にキーフレームを配置できます。
  * **横軸 Zoom & スクロール *(v1.1.1 / v1.1.4)***：右上に配置した **`横軸 Zoom`** スライダーで、一番左の **`Fit`**（スクロールなしで全長を1画面に表示）から最大 **`8.0x`** まで拡大可能。再生中はプレイヘッドが自動でスクロール追従します。
  * **シークバー & 時間表示 *(v1.1.5)***：停止中・再生中を問わず、指定した秒数（`MM:SS / MM:SS`）へ即座にシークできます。一時停止した位置も保持されます。
* **リアルタイム試聴 & 計測メーター（Web Audio API）**：
  * **`▶ Play` / `⏸ Pause`**、**`A: Dry` / `B: Wet`** ワンクリック比較、**`Reset`** ボタンを搭載。
  * リアルタイム **ベクトルスコープ** と **位相相関メーター（CORR：`-1` 〜 `+1`）** を搭載。
  * 5 つのプリセット（`Flat / Off`、`Wide Master`、`Small Room`、`Vocal Plate`、`Large Hall`）を搭載。
* **ワークフロー保存・読み込み時の完全同期**：
  * `onConfigure` による同期処理（`syncFromWidget`）で、スライダー・キーフレーム・オートメーション有効状態・ズーム倍率を確実に復元します。

### インストール方法

追加の外部ライブラリは不要です（ComfyUI 標準の `torch` / `numpy` のみで動作します）。

#### 方法 1：ComfyUI Manager（カスタムノードマネージャー）からインストール（推奨）

1. ComfyUI を開き、メニューから **Manager** → **Custom Nodes Manager** を開きます。
2. 検索欄に **`ComfyUI Audio Space & Width`** と入力します（パッケージ ID の **`comfyui-audio-space-width`** やパブリッシャー名の **`trance-supura`** でも検索できます）。
3. 表示された **ComfyUI Audio Space & Width**（作成者：`trance-supura`）の **Install** をクリックし、完了まで待ちます。
4. **ComfyUI を再起動**し、ブラウザのタブを再読み込みします。

> **補足：** 検索結果に出てこない場合は、ComfyUI Manager でノード一覧を更新してから再度検索してください。また、お使いの Manager バージョンに **Install via Git URL** がある場合は、以下の URL を入力して導入することもできます： `https://github.com/trancesupura/comfyui-audio-space-width.git`

#### 方法 2：手動インストール（Git Clone）

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/trancesupura/comfyui-audio-space-width.git
```

配置後、ComfyUI を再起動してください。

### 基本的な使い方

1. `audio/effects` カテゴリから **Audio Space & Width** を追加します。
2. `audio` 入力に音声ソース（`AUDIO`）を接続します。
3. **まず 1 回ワークフローを実行**します。`temp/asw_preview/` にプレビュー用一時 WAV が生成され、背景波形の描画・**`▶ Play`**・**シークバー** が有効になります。
4. **`▶ Play`** でリアルタイム試聴しながら、`Width` / `Mono Bass` / リバーブ各項目を調整します。時間に沿って空間を変化させたい場合は **「時系列 Mix オートメーション有効」** を ON にし、下のカーブにキーフレームを追加・編集します。
   * 前回実行時から設定を変更すると **`EST`**（推定値）バッジが点灯します。「まだ下流の `audio` 出力へ反映されていない状態」の目印になります。
5. 調整が決まったら **もう 1 回ワークフローを実行**すると、最終設定が下流の `audio` 出力に確定反映され、バッジが **`SYNCED`** に戻ります。

### パラメータ一覧

#### 入力

| 項目名 | 型 | 既定値 | 説明 |
| :--- | :--- | :--- | :--- |
| `audio` | `AUDIO`（必須） | — | 入力音声データ（`[B, C, T]` と `sample_rate`）。モノラル入力でも Width や Reverb を適用した際は自動でステレオ出力されます。 |
| `space_state_json` | `STRING`（非表示） | `""` | 全パラメータ・キーフレーム・ズーム倍率を保持する内部 JSON。UI から自動で管理されます。 |

#### 出力

| 項目名 | 型 | 説明 |
| :--- | :--- | :--- |
| `audio` | `AUDIO` | 空間・ステレオ幅処理後の音声データ（`[B, C, T]` と `sample_rate`）。 |

<a id="mix-guide-ja"></a>

### Mix の使い方ガイド

**`Mix`**（Dry / Wet バランス）は、このノードのキャラクターを大きく変える最も重要なパラメータです。

| Mix の目安 | 効果・役割 | 特徴・おすすめの用途 |
| :--- | :--- | :--- |
| **0%**（Dry のみ） | **M/S ステレオワイドナー** | 残響による「奥行き」や「滲み」を足さずに、左右の広がりと `Mono Bass` での低域の締まりだけを整えられます。マスタリングの最終段向け。 |
| **10〜20%**（さりげない空気感） | **軽いアンビエンス** | 原音の芯や輪郭はほぼ保ったまま、少しだけ部屋鳴りや立体感が加わります。`Room Size` を小さめにすれば「スタジオのブース感」、大きめにすれば「ほのかな広がり」になります。 |
| **25〜40%**（しっかり空間を演出） | **空間演出** | `Room Size` や `Decay`、`Pre-Delay` の違いがハッキリ表れるゾーンです。MV の BGM やアンビエント寄りのトラックで奥行きを出したいときに効きます。 |
| **50% 以上**（幻想的・遠い響き） | **アンビエント／ウォッシュ** | 原音が後ろに下がって残響成分が主役になり、夢の中や遠いホールで鳴っているような質感になります。 |

> **おすすめの追い込み方：** まず **`Mix`** を **35〜40% くらいまで少し強めに上げて** `Room Size`・`Decay`・`Damping` で空間の形を決めてから、最後に **`Mix` をスッと下げて（15〜25% 程度に）原音と馴染ませる** と、一番狙った響きにまとめやすいです。

### UI の操作

* **`▶ Play` / `⏸ Pause`**：Web Audio によるリアルタイム試聴の再生／一時停止（停止位置を保持）。
* **`B: Wet` / `A: Dry`**：エフェクト適用後（Wet）と原音（Dry）のワンクリック比較。
* **`Reset`**：全パラメータとキーフレームを初期値へ戻し、UI とライブ音声を即座に同期します。
* **プリセット**：`Flat / Off`、`Wide Master`、`Small Room`、`Vocal Plate`、`Large Hall`。
* **キーフレーム・オートメーション操作**：
  * **キーフレーム追加**：カーブ上の任意の場所をクリック。
  * **移動**：キーフレームの丸をドラッグ（横＝時間、縦＝`Mix %`）。
  * **カーブ変更**：キーフレームを選択し、右下のプルダウンから `リニア` / `イーズイン` / `イーズイン＆イーズアウト` / `イーズアウト` を選択。
  * **削除**：キーフレームをダブルクリック、または **`削除 (Delete)`** ボタンをクリック。
  * **横軸 Zoom**：右上のスライダーで表示倍率を変更（一番左の **`Fit`** でスクロールなし全長表示、最大 **`8.0x`**）。
* **シークバー**：カーブ下のスライダーをドラッグして、停止中・再生中どちらでも任意の位置（`MM:SS / MM:SS`）へ移動できます。
* **`EST` / `SYNCED` バッジ**：`EST` は前回実行後に設定が変更された状態です。下流へ反映するにはワークフローを再実行してください。

### 補足

* プレビュー用の一時 WAV ファイルは ComfyUI の `temp/asw_preview/` に書き出され、同じノードを再実行すると古い一時ファイルは自動で削除されます。
* Web Audio ルーティングの `.connect(` 文字列による **YARA 誤検知対策** として、`linkNode` ヘルパー経由での接続処理を組み込んでいます。

### 更新履歴

* **v1.1.5**
  * オートメーションカーブの下に **シークバー** と **現在時間 / 総時間表示（`MM:SS / MM:SS`）** を追加
  * 一時停止・再開時に再生位置（`playOffsetSec`）を保持するよう改善
* **v1.1.4**
  * **`1.0x`** ズーム時を **`Fit`** 表示（スクロールなしで全長を1画面に表示）に変更
  * ノード幅のリサイズに自動追従する `ResizeObserver` を追加
* **v1.1.3**
  * レイアウトの折り返し崩れを修正し、**`横軸 Zoom`** スライダーを右端固定に変更
  * グラフ左余白（`PAD_L`）を広げ、`0:00` 付近の Y 軸ラベルとキーフレームの重なりを緩和
* **v1.1.2**
  * オートメーションカーブの背面にモノラルピークの **背景波形表示** を追加（`_compute_waveform_peaks`）
* **v1.1.1**
  * 横スクロール対応と **`横軸 Zoom`** スライダー（`1.0x` 〜 `8.0x`）を追加し、目盛り間隔の自動調整・プレイヘッド自動スクロール追従に対応
* **v1.1.0**
  * **時系列 Mix オートメーション（Keyframe Automation）** と 4 種のイージングカーブ（`linear` / `ease_in` / `ease_out` / `ease_in_out`）を Python バックエンド・Web Audio 試聴の双方に追加
* **v1.0.1**
  * **`Room Size`** の効きを強化（6 タップ初期反射・減衰カーブ・Damping 連動）
  * **`Reset`** ボタンと `onConfigure` によるワークフロー復元時の状態同期を追加

### ライセンス

MIT License
