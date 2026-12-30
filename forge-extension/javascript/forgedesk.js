(() => {
  function install() {
    const scope = gradioApp().querySelector('#tab_txt2img');
    const paste = scope?.querySelector('#paste');
    if (!paste || scope.querySelector('#forgedesk-import')) return;
    const btn = document.createElement('button');
    btn.id = 'forgedesk-import';
    btn.type = 'button';
    btn.textContent = '从墨笺导入';
    btn.style.cssText = 'color:#90e9cc;background:#1b3b3a;border:1px solid #427b71;border-radius:7px;padding:6px 10px;cursor:pointer;min-width:100px';
    paste.parentElement.after(btn);
    btn.onclick = async () => {
      try {
        const text = await navigator.clipboard.readText();
        if (!/\nSteps: \d+, Sampler: .+, Schedule type: .+, CFG scale: .+, Seed: -?\d+, Size: \d+x\d+/.test(text)) {
          alert('请先在墨笺中点击「复制到 SD WebUI」。');
          return;
        }
        const area = scope.querySelector('#txt2img_prompt textarea');
        if (!area || !confirm('将替换文生图的提示词和采样参数。继续吗？')) return;
        area.value = text;
        area.dispatchEvent(new Event('input',{bubbles:true,composed:true}));
        setTimeout(() => paste.click(), 350);
      } catch {
        alert('无法读取剪贴板。请将参数粘贴到正向提示词框，再点击 Forge 的读取参数按钮。');
      }
    };
  }
  onUiLoaded(install);
})();
