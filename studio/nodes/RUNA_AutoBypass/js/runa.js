import { app } from "../../scripts/app.js";

// Follow the actual sockets, not screen coordinates or user-editable titles.
const kind = n => n?.comfyClass || n?.type;
const input = (node,key) => {
    const index=node?.inputs?.findIndex(x=>x.name===key) ?? -1;
    return index<0 ? null : node.getInputNode(index);
};
const allowed = new Set(["ComfySwitchNode","SamplerCustomAdvanced","BasicGuider",
    "RandomNoise","MiniMaxH3ReferenceToVideo","RunaDialogue39V2","LTXVSeparateAVLatent",
    "VRGDG_MiniMaxH3LearnedLatentUpscale","VRGDG_MiniMaxH3ReplaceUpscaledVideoLatent"]);
const marker="runa39_previous_mode";
function collect(root) {
    const seen=new Set();
    function visit(n) {
        if (!n || seen.has(n) || !allowed.has(kind(n))) return;
        seen.add(n);
        for (const socket of n.inputs || []) {
            if (socket.name!=="previous" && socket.link!=null) visit(input(n,socket.name));
        }
    }
    visit(root);
    return seen;
}
function sync(graph) {
    if (!graph) return;
    let changed=false;
    const ownership=new Map();
    for(const out of graph._nodes || []) {
        if(kind(out)!=="RunaExport39") continue;
        const panel=input(out,"plan");
        if(kind(panel)!=="RunaPanel39") continue;
        const widget=name=>panel.widgets?.find(w=>w.name===name);
        const count=Number(widget("clips")?.value);
        if(!Number.isInteger(count) || count<1 || count>20) continue;
        const preview=widget("apercu_numero");
        if(preview && Number(preview.value)>count) {
            preview.value=count;
            changed=true;
        }
        for(let i=1;i<=20;i++) {
            const branch=collect(input(out,"clip_"+i));
            for(const node of branch) ownership.set(node,Boolean(ownership.get(node)) || i<=count);
        }
    }
    for(const [node,active] of ownership) {
        const props=node.properties || (node.properties={});
        if(!active && node.mode!==4) {
            props[marker]=node.mode ?? 0;
            node.mode=4;
            changed=true;
        } else if(active && Object.prototype.hasOwnProperty.call(props,marker)) {
            if(node.mode===4) node.mode=props[marker];
            delete props[marker];
            changed=true;
        }
    }
    if(changed) graph.setDirtyCanvas?.(true,true);
}
const installed=new WeakSet();
function bind(panel) {
    if(kind(panel)!=="RunaPanel39") return;
    for(const w of panel.widgets || []) {
        if(!["clips","apercu_numero"].includes(w.name) || installed.has(w)) continue;
        const previous=w.callback;
        w.callback=function(...args) {
            const result=previous?.apply(this,args);
            queueMicrotask(()=>sync(panel.graph));
            return result;
        };
        installed.add(w);
    }
}
function refresh(graph) {
    for(const n of graph?._nodes || []) bind(n);
    sync(graph);
}
app.registerExtension({
    name:"RUNA.Dialogue39.AutoBypass",
    nodeCreated(n){bind(n);},
    afterConfigureGraph(){refresh(app.graph);},
    setup(){
        refresh(app.graph);
        // Covers tab switches, undo and widget updates that skip callbacks.
        let last=null, signature="";
        setInterval(()=>{
            const g=app.graph;
            if(!g?._nodes) return;
            const key=g._nodes.filter(n=>kind(n)==="RunaPanel39")
                .map(n=>n.id+":"+n.widgets?.find(w=>w.name==="clips")?.value).join(",");
            if(last!==g || signature!==key) {
                last=g;signature=key;
                if(key)refresh(g);
            }
        },400);
    }
});
