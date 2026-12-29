"""Antrenament LoRA de limba romana pentru Qwen4-35B-A3B (oQ8e) pe Mac, cu codul de model al oMLX.
LoRA pe atentie, Gated DeltaNet si expertul comun (ca reparatiile maghiara/poloneza); expertii rutati, n-gram,
viziunea si MTP raman inghetati. Se poate opri (Ctrl+C / SIGTERM) si relua de unde a ramas.
--init <folder>: porneste din adaptorul altei etape (acelasi rang), daca nu exista deja puncte salvate.
Date: fisier jsonl cu {"text": "..."} (text continuu) sau {"messages": [...]} (conversatie; pierdere doar pe raspuns).
Rulare cu Python-ul din oMLX (vezi ruleaza.sh)."""
import argparse,glob,json,math,os,random,re,shutil,signal,sys,time
ap=argparse.ArgumentParser()
for a,d in [("--model",os.path.join(os.environ.get("QWEN_MODEL_DIR",os.path.expanduser("~/models")),"Qwen4-35B-A3B-oQ8e-mtp")),("--data",""),("--out",""),("--steps",20),("--lr",1e-4),("--rank",16),
            ("--alpha",32.0),("--accum",4),("--max-len",1024),("--save-every",50),("--mem-cap",150.0),("--seed",0),("--min-layer",0),("--init","")]:
    ap.add_argument(a,default=d,type=type(d))
A=ap.parse_args()
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten,tree_unflatten
mx.set_memory_limit(int(A.mem_cap*2**30))
TARGET=re.compile(r"^language_model\.model\.layers\.(\d+)\.(self_attn\.(q|k|v|o)_proj|linear_attn\.(in_proj_qkv|in_proj_z|in_proj_a|in_proj_b|out_proj)|mlp\.shared_expert\.(gate|up|down)_proj)$")
def disable_kernels():
    from mlx_vlm.models.qwen4_exp import language as L,hc_fused,attn_fused
    if hasattr(L,"_DEPTHWISE_CONV_STATE"):L._DEPTHWISE_CONV_STATE["enabled"]=False
    if hasattr(L,"_EAGER_DISPATCH"):L._EAGER_DISPATCH=False
    hc_fused._DISABLED=True
    for f in("compatible","prefill_compatible","dense_compatible","write_enabled","enabled"):
        if hasattr(hc_fused,f):setattr(hc_fused,f,lambda *a,**k:False)
    attn_fused.MAX_ROWS=0
    for f in("ready","prep_ready","rows_available"):
        if hasattr(attn_fused,f):setattr(attn_fused,f,lambda *a,**k:False)
    if hasattr(attn_fused,"row_plan"):attn_fused.row_plan=lambda *a,**k:None
def load():
    from omlx.patches.mlx_vlm_qwen4_exp_compat import configure_qwen4_exp_runtime
    mode=configure_qwen4_exp_runtime(A.model,mode="resident",mtp_enabled=False)
    import mlx_vlm
    model,proc=mlx_vlm.load(A.model,trust_remote_code=True,lazy=True)
    disable_kernels();model.freeze()
    return model,getattr(proc,"tokenizer",proc),mode
def add_lora(model):
    from mlx_vlm.trainer.peft.lora_layers import LoRALinear
    tg=[(n,m) for n,m in model.named_modules() if (mm:=TARGET.match(n)) and int(mm.group(1))>=A.min_layer and isinstance(m,(nn.Linear,nn.QuantizedLinear))]
    for n,m in tg:
        pn,at=n.rsplit(".",1);par=model
        for p in pn.split("."):par=par[int(p)] if p.isdigit() else getattr(par,p)
        setattr(par,at,LoRALinear.from_base(m,r=A.rank,scale=A.alpha/A.rank))
    return [n for n,_ in tg]
def encode(tok,row):
    if "text" in row:
        ids=tok.encode(row["text"],add_special_tokens=False)[:A.max_len];return ids,[(1,len(ids))]
    msgs=row["messages"];kw=dict(tokenize=True,enable_thinking=False)
    if row.get("tools"):kw["tools"]=row["tools"]
    p=tok.apply_chat_template(msgs[:-1],add_generation_prompt=True,**kw);full=tok.apply_chat_template(msgs,add_generation_prompt=False,**kw)
    p=list(p[0] if p and isinstance(p[0],list) else p);full=list(full[0] if full and isinstance(full[0],list) else full)
    full=full[:A.max_len];return full,[(len(p),len(full))]
def save(step,model,opt,cursor):
    d=os.path.join(A.out,f"step_{step:06d}");t=d+".tmp";shutil.rmtree(t,ignore_errors=True);os.makedirs(t)
    mx.save_safetensors(os.path.join(t,"adapters.safetensors"),dict(tree_flatten(model.trainable_parameters())))
    mx.save_safetensors(os.path.join(t,"optimizer.safetensors"),{k:v for k,v in tree_flatten(opt.state) if isinstance(v,mx.array)})
    json.dump({"step":step,"cursor":cursor},open(os.path.join(t,"state.json"),"w"));os.replace(t,d)
    for old in sorted(glob.glob(os.path.join(A.out,"step_??????")))[:-3]:shutil.rmtree(old,ignore_errors=True)
def main():
    t0=time.time();model,tok,mode=load();names=add_lora(model);model.train()
    for i,l in enumerate(model.language_model.model.layers):
        if i<A.min_layer:l.eval()
    ntr=sum(v.size for _,v in tree_flatten(model.trainable_parameters()))
    print(f"incarcat in {time.time()-t0:.0f}s, PLE {mode}, tinte LoRA {len(names)}, parametri antrenabili {ntr/1e6:.1f}M",flush=True)
    rows=[json.loads(l) for l in open(A.data,encoding="utf-8")];random.Random(A.seed).shuffle(rows)
    opt=optim.AdamW(learning_rate=A.lr,weight_decay=0.0);step=cursor=0
    last=sorted(glob.glob(os.path.join(A.out,"step_??????")))
    if last:
        st=json.load(open(os.path.join(last[-1],"state.json")));step,cursor=st["step"],st["cursor"]
        model.load_weights(os.path.join(last[-1],"adapters.safetensors"),strict=False)
        opt.state=tree_unflatten(list(mx.load(os.path.join(last[-1],"optimizer.safetensors")).items()));print("reluat de la pasul",step,flush=True)
    elif A.init:
        model.load_weights(os.path.join(A.init,"adapters.safetensors"),strict=False);print("pornit din adaptorul",A.init,flush=True)
    def lr_at(s):
        w=max(1,int(0.05*A.steps));return A.lr*(s/w if s<w else 0.1+0.9*0.5*(1+math.cos(math.pi*(s-w)/max(1,A.steps-w))))
    def loss_fn(m,ids,pos,tgt):
        out=m.language_model(ids[None,:-1]);lg=(out.logits if hasattr(out,"logits") else out)[0][pos].astype(mx.float32)
        return mx.mean(mx.logsumexp(lg,axis=-1)-mx.take_along_axis(lg,tgt[:,None],axis=-1)[:,0])
    vg=nn.value_and_grad(model,loss_fn);stop={"v":False}
    signal.signal(signal.SIGTERM,lambda *a:stop.update(v=True));signal.signal(signal.SIGINT,lambda *a:stop.update(v=True))
    os.makedirs(A.out,exist_ok=True);acc=None;n=0;ls=0;nt=0;tl=time.time()
    while step<A.steps and not stop["v"]:
        row=rows[cursor%len(rows)];cursor+=1
        ids,sp_=encode(tok,row)
        pos=[p-1 for a,e in sp_ for p in range(max(a,1),e)]
        if len(pos)<8:continue
        l,g=vg(model,mx.array(ids),mx.array(pos),mx.array([ids[p+1] for p in pos]));g=tree_flatten(g)
        acc=g if acc is None else [(k,x+y) for (k,x),(_,y) in zip(acc,g)];mx.eval([v for _,v in acc])
        ls+=float(l.item());nt+=len(pos);n+=1
        if n==A.accum:
            opt.learning_rate=lr_at(step);opt.update(model,tree_unflatten([(k,v/n) for k,v in acc]));mx.eval(model.trainable_parameters(),opt.state)
            step+=1;dt=time.time()-tl;tl=time.time()
            print(f"pas {step}/{A.steps} pierdere {ls/n:.4f} tokeni {nt} {nt/dt:.0f} tok/s {dt:.1f}s varf {mx.get_peak_memory()/2**30:.1f}GiB",flush=True)
            acc=None;n=0;ls=0;nt=0
            if step%A.save_every==0:save(step,model,opt,cursor)
    if step%A.save_every:save(step,model,opt,cursor)
    if step>=A.steps:
        fin=os.path.join(A.out,"final");os.makedirs(fin,exist_ok=True)
        mx.save_safetensors(os.path.join(fin,"adapters.safetensors"),dict(tree_flatten(model.trainable_parameters())))
        json.dump({"fine_tune_type":"lora","num_layers":40,"lora_parameters":{"rank":A.rank,"scale":A.alpha/A.rank,"dropout":0.0,"keys":sorted({n.split(".layers.")[1].split(".",1)[1] for n in names})}},open(os.path.join(fin,"adapter_config.json"),"w"),indent=1)
        print("GATA",fin,flush=True)
    else:print("OPRIT la pasul",step,flush=True)
main()
