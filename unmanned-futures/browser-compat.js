/* Small standard-API fallbacks for offline browsers and embedded teaching hosts.
   Native implementations take precedence. No remote code or alternate storage. */
(() => {
  "use strict";
  if (!Object.hasOwn) Object.defineProperty(Object,"hasOwn",{
    configurable:true,writable:true,value:(object,key)=>Object.prototype.hasOwnProperty.call(object,key)
  });
  if (!Array.prototype.at) Object.defineProperty(Array.prototype,"at",{
    configurable:true,writable:true,value:function(index){
      if(this==null)throw new TypeError("Array.at requires an array-like receiver.");
      const array=Object(this),length=Math.min(Math.max(Number(array.length)||0,0),Number.MAX_SAFE_INTEGER);
      let offset=Number(index)||0;
      if(!Number.isFinite(offset))return undefined;
      offset=Math.trunc(offset);if(offset<0)offset+=length;
      return offset>=0&&offset<length?array[offset]:undefined;
    }
  });
  for(const Type of [Element,Document,DocumentFragment]) {
    if(Type.prototype.replaceChildren)continue;
    Object.defineProperty(Type.prototype,"replaceChildren",{configurable:true,writable:true,value:function(...children){
      const owner=this.ownerDocument||this,fragment=owner.createDocumentFragment();
      for(const child of children)fragment.append(child instanceof Node?child:owner.createTextNode(String(child)));
      while(this.firstChild)this.removeChild(this.firstChild);
      this.appendChild(fragment);
    }});
  }
  if(window.crypto&&!window.crypto.randomUUID) Object.defineProperty(window.crypto,"randomUUID",{
    configurable:true,value:()=>{
      const bytes=window.crypto.getRandomValues(new Uint8Array(16));
      bytes[6]=(bytes[6]&15)|64;bytes[8]=(bytes[8]&63)|128;
      const hex=Array.from(bytes,n=>n.toString(16).padStart(2,"0")).join("");
      return [hex.slice(0,8),hex.slice(8,12),hex.slice(12,16),hex.slice(16,20),hex.slice(20)].join("-");
    }
  });
  // Older engines understand grid gap but ignore it in flex layout.
  const gapProbe=document.createElement("div");
  gapProbe.style.cssText="display:flex;flex-direction:column;row-gap:1px;position:absolute;left:-9999px;visibility:hidden";
  for(let i=0;i<2;i++){const child=document.createElement("div");child.style.height="1px";gapProbe.appendChild(child);}
  document.body.appendChild(gapProbe);
  if(gapProbe.scrollHeight!==3)document.documentElement.classList.add("legacy-flex-gap");
  gapProbe.remove();
})();
