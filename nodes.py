import hashlib
import json
import math
import os
import re
import uuid
import wave

import numpy as np
import torch
import folder_paths


VALID_CURVES = {"linear", "ease_in", "ease_out", "ease_in_out"}


def _safe_float(val, default, lo, hi):
    try:
        n = float(val)
        if not math.isfinite(n):
            return default
        return max(lo, min(hi, n))
    except Exception:
        return default


def _parse_keyframes(raw_kfs):
    if not isinstance(raw_kfs, list):
        return []
    kfs = []
    for item in raw_kfs:
        if not isinstance(item, dict):
            continue
        t = _safe_float(item.get("t", 0.0), 0.0, 0.0, 86400.0)
        mix = _safe_float(item.get("mix", 20.0), 20.0, 0.0, 100.0)
        curve = str(item.get("curve", "linear"))
        if curve not in VALID_CURVES:
            curve = "linear"
        kfs.append({"t": t, "mix": mix, "curve": curve})
    kfs.sort(key=lambda x: x["t"])
    return kfs


def _parse_params(raw_json):
    defaults = {
        "width": 100.0,          # % (0..200)
        "mono_bass": 0.0,        # Hz (0 = OFF, 60..250)
        "mix": 20.0,             # % (0..100)
        "room_size": 0.5,        # 0.1..1.0
        "decay": 1.5,            # s (0.2..5.0)
        "pre_delay": 20.0,       # ms (0..100)
        "damping": 8000.0,       # Hz (1000..16000)
        "out_gain_db": 0.0,      # dB (-12..+12)
        "bypass": False,
        "mix_auto_enabled": False,
        "mix_keyframes": [],
        "curve_zoom": 1.0,
    }
    if not raw_json:
        return defaults
    try:
        obj = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
        if not isinstance(obj, dict):
            return defaults
    except Exception:
        return defaults

    return {
        "width": _safe_float(obj.get("width", defaults["width"]), defaults["width"], 0.0, 200.0),
        "mono_bass": _safe_float(obj.get("mono_bass", defaults["mono_bass"]), defaults["mono_bass"], 0.0, 250.0),
        "mix": _safe_float(obj.get("mix", defaults["mix"]), defaults["mix"], 0.0, 100.0),
        "room_size": _safe_float(obj.get("room_size", defaults["room_size"]), defaults["room_size"], 0.1, 1.0),
        "decay": _safe_float(obj.get("decay", defaults["decay"]), defaults["decay"], 0.2, 5.0),
        "pre_delay": _safe_float(obj.get("pre_delay", defaults["pre_delay"]), defaults["pre_delay"], 0.0, 100.0),
        "damping": _safe_float(obj.get("damping", defaults["damping"]), defaults["damping"], 1000.0, 16000.0),
        "out_gain_db": _safe_float(obj.get("out_gain_db", defaults["out_gain_db"]), defaults["out_gain_db"], -12.0, 12.0),
        "bypass": bool(obj.get("bypass", False)),
        "mix_auto_enabled": bool(obj.get("mix_auto_enabled", False)),
        "mix_keyframes": _parse_keyframes(obj.get("mix_keyframes", [])),
        "curve_zoom": _safe_float(obj.get("curve_zoom", defaults["curve_zoom"]), defaults["curve_zoom"], 1.0, 8.0),
    }


def _apply_easing_np(u, curve):
    """u: numpy float32 array in [0, 1]"""
    if curve == "ease_in":
        return u * u
    if curve == "ease_out":
        return 1.0 - (1.0 - u) * (1.0 - u)
    if curve == "ease_in_out":
        return np.where(u < 0.5, 2.0 * u * u, 1.0 - ((-2.0 * u + 2.0) ** 2) * 0.5)
    return u


def _build_mix_curve(t_len, sr, keyframes, fallback_mix_pct):
    """Build per-sample wet mix ratio array [0.0..1.0] of length t_len."""
    if t_len <= 0:
        return np.zeros((0,), dtype=np.float32)
    if not keyframes:
        return np.full((t_len,), fallback_mix_pct / 100.0, dtype=np.float32)

    kfs = sorted(keyframes, key=lambda x: x["t"])
    times = np.arange(t_len, dtype=np.float64) / float(sr)
    out = np.empty((t_len,), dtype=np.float32)

    first_t = kfs[0]["t"]
    first_v = kfs[0]["mix"] / 100.0
    last_t = kfs[-1]["t"]
    last_v = kfs[-1]["mix"] / 100.0

    out[times <= first_t] = first_v
    out[times >= last_t] = last_v

    for i in range(len(kfs) - 1):
        t0 = kfs[i]["t"]
        v0 = kfs[i]["mix"] / 100.0
        curve = kfs[i]["curve"]
        t1 = kfs[i + 1]["t"]
        v1 = kfs[i + 1]["mix"] / 100.0
        if t1 <= t0:
            continue
        mask = (times > t0) & (times < t1)
        if not np.any(mask):
            continue
        u = ((times[mask] - t0) / (t1 - t0)).astype(np.float32)
        eased = _apply_easing_np(u, curve)
        out[mask] = v0 + (v1 - v0) * eased

    return np.clip(out, 0.0, 1.0)


def _apply_ms_width_and_mono_bass(audio_2ch, sr, width_pct, mono_bass_hz):
    """audio_2ch: numpy float32 array shape (2, T)"""
    if abs(width_pct - 100.0) < 1e-4 and mono_bass_hz < 1.0:
        return audio_2ch

    left = audio_2ch[0]
    right = audio_2ch[1]
    mid = 0.5 * (left + right)
    side = 0.5 * (left - right)

    width_gain = width_pct / 100.0
    side = side * width_gain

    if mono_bass_hz >= 10.0:
        n = side.shape[0]
        if n > 0:
            freqs = np.fft.rfftfreq(n, d=1.0 / sr)
            ratio = freqs / float(mono_bass_hz)
            h_hp = (ratio ** 2) / (1.0 + ratio ** 2)
            side_spec = np.fft.rfft(side)
            side = np.fft.irfft(side_spec * h_hp, n=n).astype(np.float32)

    out_l = mid + side
    out_r = mid - side
    return np.stack([out_l, out_r], axis=0).astype(np.float32)


def _generate_stereo_ir(sr, room_size, decay, pre_delay_ms, damping_hz):
    """Generate deterministic stereo algorithmic IR (2, ir_len) with clear Room Size response."""
    seed_str = f"{sr}_{room_size:.3f}_{decay:.3f}_{pre_delay_ms:.1f}_{damping_hz:.1f}"
    seed = int(hashlib.md5(seed_str.encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)

    size_scale = 0.35 + 1.15 * room_size
    eff_decay = max(0.08, decay * size_scale)

    pre_samples = int(sr * (pre_delay_ms / 1000.0))
    tail_len = max(64, int(sr * eff_decay))
    ir_len = pre_samples + tail_len

    ir = np.zeros((2, ir_len), dtype=np.float32)

    base_taps_ms = [7.0, 13.0, 21.0, 31.0, 44.0, 59.0]
    er_gain = 0.45 + 0.35 * room_size
    for idx, t_ms in enumerate(base_taps_ms):
        tap_l_ms = t_ms * (0.25 + 1.45 * room_size)
        tap_r_ms = tap_l_ms * (1.07 + 0.05 * ((idx % 2) * 2 - 1))
        pos_l = pre_samples + int(sr * (tap_l_ms / 1000.0))
        pos_r = pre_samples + int(sr * (tap_r_ms / 1000.0))
        amp = er_gain * (0.78 ** idx)
        if 0 <= pos_l < ir_len:
            ir[0, pos_l] += amp * (1.0 if idx % 2 == 0 else -0.9)
        if 0 <= pos_r < ir_len:
            ir[1, pos_r] += amp * (-0.95 if idx % 2 == 0 else 1.0)

    t = np.linspace(0.0, eff_decay, tail_len, dtype=np.float32)
    env_exp = np.exp(-6.9 * t / max(0.05, eff_decay))
    attack_len = max(1, int(sr * (0.004 + 0.055 * room_size)))
    attack_env = np.ones(tail_len, dtype=np.float32)
    if attack_len < tail_len:
        attack_env[:attack_len] = np.linspace(0.0, 1.0, attack_len, dtype=np.float32)

    env = env_exp * attack_env
    eff_damping = max(400.0, damping_hz * (1.25 - 0.45 * room_size))

    for ch in range(2):
        noise = rng.standard_normal(tail_len).astype(np.float32)
        tail = noise * env

        freqs = np.fft.rfftfreq(tail_len, d=1.0 / sr)
        h_lp = 1.0 / (1.0 + (freqs / eff_damping) ** 2)
        h_hp = (freqs / 120.0) ** 2 / (1.0 + (freqs / 120.0) ** 2)
        spec = np.fft.rfft(tail)
        filtered = np.fft.irfft(spec * h_lp * h_hp, n=tail_len).astype(np.float32)
        ir[ch, pre_samples:] += filtered

    rms = np.sqrt(np.mean(ir ** 2)) + 1e-8
    ir *= (0.12 / rms)
    return ir


def _fft_convolve_stereo(audio_2ch, ir_2ch):
    t_len = audio_2ch.shape[1]
    l_len = ir_2ch.shape[1]
    n_fft = 1 << int(math.ceil(math.log2(max(1, t_len + l_len - 1))))

    out = np.zeros((2, t_len), dtype=np.float32)
    for ch in range(2):
        sig_fft = np.fft.rfft(audio_2ch[ch], n=n_fft)
        ir_fft = np.fft.rfft(ir_2ch[ch], n=n_fft)
        conv = np.fft.irfft(sig_fft * ir_fft, n=n_fft)
        out[ch] = conv[:t_len].astype(np.float32)
    return out


def _compute_waveform_peaks(audio_2ch, num_bins=1024):
    """Compute normalized mono peak envelope (list of floats in [0.0..1.0])."""
    mono = 0.5 * (audio_2ch[0] + audio_2ch[1])
    t_len = mono.shape[0]
    if t_len == 0:
        return []
    bins = min(num_bins, t_len)
    edges = np.linspace(0, t_len, bins + 1, dtype=np.int64)
    abs_mono = np.abs(mono)
    peaks = np.zeros(bins, dtype=np.float32)
    for i in range(bins):
        s, e = edges[i], edges[i + 1]
        if e > s:
            peaks[i] = float(np.max(abs_mono[s:e]))
    max_p = float(np.max(peaks))
    if max_p > 1e-6:
        peaks = peaks / max_p
    return [round(float(x), 3) for x in peaks]


def _sanitize_node_id(raw_id):
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw_id or "0"))
    return cleaned[:64] if cleaned else "0"


def _save_preview_wav(audio_2ch, sr, unique_id):
    temp_dir = folder_paths.get_temp_directory()
    sub = "asw_preview"
    out_dir = os.path.realpath(os.path.join(temp_dir, sub))
    os.makedirs(out_dir, exist_ok=True)

    safe_id = _sanitize_node_id(unique_id)
    prefix = f"asw_{safe_id}_"
    for fn in os.listdir(out_dir):
        if fn.startswith(prefix) and fn.endswith(".wav"):
            old_path = os.path.realpath(os.path.join(out_dir, fn))
            if os.path.commonpath([out_dir, old_path]) == out_dir:
                try:
                    os.remove(old_path)
                except OSError:
                    pass

    peak = float(np.max(np.abs(audio_2ch))) if audio_2ch.size > 0 else 0.0
    scale = 1.0
    data = audio_2ch
    if peak > 1.0:
        scale = peak
        data = audio_2ch / scale

    filename = f"{prefix}{uuid.uuid4().hex[:8]}.wav"
    filepath = os.path.realpath(os.path.join(out_dir, filename))
    if os.path.commonpath([out_dir, filepath]) != out_dir:
        raise ValueError("Invalid preview file path.")

    interleaved = np.clip(data.T, -1.0, 1.0)
    pcm16 = (interleaved * 32767.0).astype(np.int16)

    with wave.open(filepath, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm16.tobytes())

    return filename, sub, float(scale)


class AudioSpaceWidth:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
            },
            "optional": {
                "space_state_json": ("STRING", {"default": "", "multiline": False}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "process"
    CATEGORY = "audio/effects"
    OUTPUT_NODE = False

    def process(self, audio, space_state_json="", unique_id="0"):
        waveform = audio["waveform"]
        sr = int(audio["sample_rate"])
        params = _parse_params(space_state_json)

        b_size, ch_count, t_len = waveform.shape
        out_list = []
        preview_info = None

        use_auto = params["mix_auto_enabled"] and len(params["mix_keyframes"]) > 0
        wet_curve = None
        if use_auto:
            wet_curve = _build_mix_curve(t_len, sr, params["mix_keyframes"], params["mix"])
            need_reverb = bool(np.max(wet_curve) > 1e-4) if wet_curve.size > 0 else False
        else:
            wet_mix = params["mix"] / 100.0
            need_reverb = wet_mix > 1e-4

        ir = None
        if not params["bypass"] and need_reverb:
            ir = _generate_stereo_ir(
                sr,
                params["room_size"],
                params["decay"],
                params["pre_delay"],
                params["damping"],
            )

        for b in range(b_size):
            w_np = waveform[b].detach().cpu().numpy().astype(np.float32)
            if ch_count == 1:
                dry_2ch = np.stack([w_np[0], w_np[0]], axis=0)
            else:
                dry_2ch = w_np[:2]

            if b == 0:
                p_file, p_sub, p_scale = _save_preview_wav(dry_2ch, sr, str(unique_id))
                peaks = _compute_waveform_peaks(dry_2ch, num_bins=1024)
                preview_info = {
                    "preview_file": p_file,
                    "preview_subfolder": p_sub,
                    "preview_scale": p_scale,
                    "sample_rate": sr,
                    "duration": float(t_len / max(1, sr)),
                    "waveform_peaks": peaks,
                }

            if params["bypass"]:
                processed = dry_2ch
            else:
                widened = _apply_ms_width_and_mono_bass(
                    dry_2ch, sr, params["width"], params["mono_bass"]
                )

                if need_reverb and ir is not None:
                    reverb_wet = _fft_convolve_stereo(widened, ir)
                    if use_auto and wet_curve is not None:
                        wc = wet_curve[np.newaxis, :]
                        mixed = widened * (1.0 - wc) + reverb_wet * wc
                    else:
                        mixed = widened * (1.0 - wet_mix) + reverb_wet * wet_mix
                else:
                    mixed = widened

                out_lin = 10.0 ** (params["out_gain_db"] / 20.0)
                processed = np.tanh(mixed * out_lin).astype(np.float32)

            if ch_count == 1 and abs(params["width"]) < 1e-4 and not need_reverb:
                out_list.append(torch.from_numpy(processed[:1]))
            else:
                out_list.append(torch.from_numpy(processed))

        out_tensor = torch.stack(out_list, dim=0).to(waveform.device, dtype=waveform.dtype)
        out_audio = {"waveform": out_tensor, "sample_rate": sr}

        return {
            "ui": {
                "space_preview": [preview_info] if preview_info else [],
                "applied_params": [params],
            },
            "result": (out_audio,),
        }


NODE_CLASS_MAPPINGS = {
    "AudioSpaceWidth": AudioSpaceWidth,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "AudioSpaceWidth": "Audio Space & Width",
}
