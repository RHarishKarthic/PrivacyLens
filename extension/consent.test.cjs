const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const test = require('node:test');
function fixture() {
    const data = {};
    const target = { type:'checkbox', tagName:'INPUT', checked:false, style:{}, isConnected:true,
        dispatchEvent(){}, click(){ this.checked = !this.checked; } };
    const sandbox = {
        window:{location:{hostname:'example.test'}}, document:{readyState:'loading',addEventListener(){},
            querySelector:s=>s==='#switch'?target:null},
        MouseEvent:class {}, console, setTimeout:fn=>fn(),
        chrome:{ storage:{local:{set:async v=>Object.assign(data,v)}} }
    };
    vm.runInNewContext(fs.readFileSync(process.argv[2] || __dirname+'/content.js','utf8'),sandbox);
    return { data, target, apply: (actions, outcome='CUSTOMIZED')=>sandbox.applyAndRecord({outcome, actions},{}) };
}
test('empty and missing actions cannot succeed',async()=>{
    const {apply,data} = fixture();
    assert.equal(await apply([]),'blocked');
    assert.equal(await apply([{type:'click',selector:'#missing'}]),'blocked');
    assert.equal(data['example.test'].feedback,undefined);
});
test('toggle once and preserve correct state without claiming persistence',async()=>{
    const {apply,data,target} = fixture();
    const plan = [{type:'toggle_on',selector:'#switch'}];
    for (let i=0;i<2;i++) {
        assert.equal(await apply(plan),'unverified');
        assert.equal(target.checked,true);
    }
    assert.equal(data['example.test'].actionLog.length,1);
    target.click=()=>{};
    assert.equal(await apply([{type:'toggle_off',selector:'#switch'}]),'blocked');
});
