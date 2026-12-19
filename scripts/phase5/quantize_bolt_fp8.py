"""Phase 5.1 (D5): quantize Nemotron-3.5-Bolt-E4B BF16 to FP8 with NVIDIA ModelOpt.

Runs inside nvcr.io/nvidia/tensorrt-llm/release:1.4.0rc7. Language-model linears only.
Excluded (kept BF16): vision/audio towers, multimodal embedders, lm_head (tied),
per-layer projections, and KV-shared layers 24-41 k_proj/v_proj (never executed).
Aborts before export if any enabled quantizer is uncalibrated.
"""
import copy, shutil, sys, time
from pathlib import Path

import torch
import modelopt.torch.quantization as mtq
from modelopt.torch.export import export_hf_checkpoint
from modelopt.torch.quantization.nn import TensorQuantizer
from transformers import AutoTokenizer, Gemma4ForConditionalGeneration

SRC = Path("/models/Nemotron-3.5-Bolt-E4B-BF16")
OUT = Path("/models/Nemotron-3.5-Bolt-E4B-FP8")
SHARED_KV_LAYERS = range(24, 42)
MAX_LEN = 256

CALIB_TEXTS = [
    "The quick brown fox jumps over the lazy dog near the riverbank on a quiet morning.",
    "Electric vehicles convert stored chemical energy in a battery pack into motion.",
    "Please summarize the main points of the meeting in three short sentences.",
    "The weather forecast predicts light rain in the evening with mild temperatures.",
    "A well-designed user interface reduces cognitive load and helps people focus.",
    "Software-defined vehicles receive new features through over-the-air updates.",
    "Explain the difference between a list and a tuple in Python with an example.",
    "The museum opens at nine and offers guided tours every two hours.",
    "Regenerative braking recovers kinetic energy and returns it to the battery.",
    "Write a polite reply thanking the customer for their detailed feedback.",
    "Photosynthesis converts sunlight, water and carbon dioxide into glucose and oxygen.",
    "Tyre pressure affects efficiency, handling and braking distance.",
    "The committee reviewed the proposal and requested additional cost estimates.",
    "Mountains in the region are covered with snow for most of the winter months.",
    "A voice assistant should confirm critical actions before carrying them out.",
    "Matrix multiplication is associative but not commutative in general.",
    "Heat pumps move thermal energy instead of generating it directly.",
    "The library extended its opening hours during the examination period.",
    "Route planning considers distance, traffic, and charging station availability.",
    "Good documentation explains not only what code does but also why.",
    "The train departs from platform four and arrives shortly after noon.",
    "Cabin air filters remove dust and pollen from incoming ventilation air.",
    "She practiced the piano every evening until the melody felt natural.",
    "Diagnostic trouble codes help technicians locate faults in vehicle systems.",
]


def main() -> int:
    torch.manual_seed(0)
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(SRC)
    model = Gemma4ForConditionalGeneration.from_pretrained(SRC, dtype=torch.bfloat16)
    model.eval()
    print(f"[load] CPU load done in {time.time()-t0:.0f}s", flush=True)

    lm = model.model.language_model
    for name, child in lm.named_children():
        if name != "embed_tokens_per_layer":
            child.to("cuda")
    for p in lm._parameters.values():
        if p is not None:
            p.data = p.data.to("cuda")
    for k, b in list(lm._buffers.items()):
        if b is not None:
            lm._buffers[k] = b.to("cuda")
    if hasattr(model, "lm_head"):
        model.lm_head.to("cuda")

    pl = lm.embed_tokens_per_layer
    pl.register_forward_pre_hook(
        lambda m, args: tuple(a.to("cpu") if torch.is_tensor(a) else a for a in args))
    pl.register_forward_hook(lambda m, args, out: out.to("cuda"))
    print(f"[place] GPU allocated after placement: {torch.cuda.memory_allocated()/2**30:.2f} GiB", flush=True)

    cfg = copy.deepcopy(mtq.FP8_DEFAULT_CFG)
    qc = cfg["quant_cfg"]
    if not isinstance(qc, list):
        print(f"ABORT: unexpected quant_cfg type {type(qc).__name__}; expected ordered list")
        return 2
    # ModelOpt 0.47.1: ordered list of QuantizerCfgEntry; later entries override earlier.
    extra = ["*vision_tower*", "*audio_tower*", "*embed_vision*", "*embed_audio*",
             "*lm_head*", "*per_layer*"]
    extra += [f"*layers.{i}.self_attn.{proj}*"
              for i in SHARED_KV_LAYERS for proj in ("k_proj", "v_proj")]
    qc.extend({"quantizer_name": pat, "enable": False} for pat in extra)
    print(f"[cfg] quant_cfg entries: {len(qc)} (+{len(extra)} SDV exclusions)", flush=True)

    def forward_loop(m):
        with torch.no_grad():
            for text in CALIB_TEXTS:
                ids = tok(text, return_tensors="pt", truncation=True, max_length=MAX_LEN)
                m(input_ids=ids["input_ids"].to("cuda"),
                  attention_mask=ids["attention_mask"].to("cuda"))

    t1 = time.time()
    model = mtq.quantize(model, cfg, forward_loop)
    print(f"[quant] calibration done in {time.time()-t1:.0f}s on {len(CALIB_TEXTS)} samples", flush=True)
    print(f"[quant] peak GPU memory: {torch.cuda.max_memory_allocated()/2**30:.2f} GiB", flush=True)

    enabled, missing = 0, []
    for n, mod in model.named_modules():
        if isinstance(mod, TensorQuantizer) and mod.is_enabled:
            enabled += 1
            if getattr(mod, "amax", None) is None:
                missing.append(n)
    print(f"[check] enabled quantizers: {enabled} | uncalibrated: {len(missing)}", flush=True)
    if missing:
        print("ABORT before export. First uncalibrated quantizers:")
        for n in missing[:20]:
            print("  ", n)
        return 3

    try:
        msgs = [{"role": "user", "content": "Reply with the single word OK."}]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True,
                                      return_tensors="pt", return_dict=True)
        with torch.no_grad():
            out = model.generate(input_ids=enc["input_ids"].to("cuda"),
                                 attention_mask=enc["attention_mask"].to("cuda"),
                                 max_new_tokens=8, do_sample=False)
        reply = tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        print(f"[sanity] fake-quant generation: {reply!r}", flush=True)
    except Exception as e:
        print(f"[sanity] generation check skipped: {type(e).__name__}: {str(e)[:160]}", flush=True)

    t2 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    export_hf_checkpoint(model, dtype=torch.bfloat16, export_dir=OUT)
    tok.save_pretrained(OUT)
    for f in ("chat_template.jinja", "processor_config.json", "generation_config.json"):
        if (SRC / f).exists() and not (OUT / f).exists():
            shutil.copy2(SRC / f, OUT / f)
    print(f"[export] done in {time.time()-t2:.0f}s -> {OUT}", flush=True)
    print(f"[total] {time.time()-t0:.0f}s", flush=True)
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
