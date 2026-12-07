const assert=require('assert'),Q=require('./dist/queue_state.js');
const ready={slug:'ready',kind:'gameplay',captureState:'ready',previewUrl:'/preview/ready',state:'review'};
const cases=[ready,{...ready,slug:'failed',captureState:'failed'}, {...ready,slug:'approved',creatorState:'approved'}, {...ready,slug:'editing',creatorState:'rendering'}, {...ready,slug:'posted',post:{state:'uploaded',remote_id:'TEST',actual_privacy:'private'}}, {...ready,slug:'sending',post:{state:'uploading',remote_id:'TEST'}},{...ready,slug:'rejected',state:'rejected'}];
assert.deepEqual(Q.counts(cases),{all:6,review:1,approved:1,pending:3,sent:1});
for(const c of cases){const filters=['review','approved','pending','sent'].filter(f=>Q.select([c],f).length);assert.equal(filters.length,c.state==='rejected'?0:1)}
assert.equal(Q.select(cases,'all').length,6);assert.equal(Q.counts([ready,{...ready}]).review,1);assert.equal(Q.select(cases,'review').length,1);console.log('PASS: contador = vídeos exibidos; falhas/preparação separados; sem duplicatas; rejeitados fora de Todos.');

assert.equal(Q.status({...ready,post:{state:'uploaded',remote_id:'PUBLIC',actual_privacy:'public'}}),'sent');
assert.equal(Q.status({...ready,post:{state:'uncertain',remote_id:'MAYBE'}}),'pending');
