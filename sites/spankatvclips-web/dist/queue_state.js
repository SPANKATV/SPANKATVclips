(function(root){
 const failed=new Set(['failed','processing','locating_vod','waiting_vod','awaiting_editor','editing']);
 function playable(c){return c.kind==='gameplay'?c.captureState==='ready'&&c.hasPreview!==false&&!!c.previewUrl:!failed.has(c.captureState)&&!!c.url&&!!c.slug}
 function status(c){
  if(c.deleted||c.state==='rejected'||c.creatorState==='rejected')return 'deleted';
  if(c.post?.state==='uploaded'&&c.post.remote_id&&c.post.actual_privacy==='private')return 'sent';
  if(c.post||c.creatorState==='rendering'||!playable(c))return 'pending';
  return c.creatorState==='approved'||c.state==='approved'?'approved':'review';
 }
 function unique(clips){const seen=new Set();return clips.filter((c,i)=>{const key=c.editorId||c.creatorId||c.slug||'item-'+i;if(seen.has(key))return false;seen.add(key);return true})}
 function select(clips,filter){return unique(clips).filter(c=>status(c)!=='deleted'&&(filter==='all'||status(c)===filter))}
 function counts(clips){const out={all:0,review:0,approved:0,pending:0,sent:0};for(const c of unique(clips)){const s=status(c);if(s!=='deleted'){out[s]++;out.all++}}return out}
 const api={status,playable,select,counts};root.SpankaQueueState=api;if(typeof module!=='undefined')module.exports=api;
})(globalThis);
