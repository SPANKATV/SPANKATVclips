from publication_text import description_with_promotion
"""Use Creator review, account selection and private-upload reservation unchanged."""
from pathlib import Path
import math,time
from store import Store
import media
from private_upload import prepare_private,youtube_status
from connections import publish_youtube,YouTubeUploadRefused
class Bridge:
    def __init__(self,engine,pool,data):self.engine=engine;self.pool=pool;self.data=Path(data);self.db=Store(self.data/'creator.sqlite3')
    def item(self,job_id):
        job=next((j for j in self.engine.journal.list() if j['id']==job_id),None)
        if not job or not job.get('creator_id'):raise ValueError('Aguarde a prévia do editor ficar pronta.')
        return self.db.get(job['creator_id'])
    def preview_path(self,job):
        if job.get('creator_id'):
            try:
                item=self.db.get(job['creator_id'])
                if item.get('output'):
                    path=(self.data/item['output']).resolve()
                    if path.is_file():return path
            except ValueError:pass
        return Path(job.get('output',''))
    def sync_sent(self,job,item,receipt):
        if not receipt or receipt.get('local_cleaned') or not receipt.get('remote_id') or receipt.get('state') not in ('uploaded','visibility_review'):return
        if item.get('thumbnail_options') and not receipt.get('thumbnail_remote_reviewed'):return
        if time.time()-receipt.get('cleanup_checked_at',0)<30:return
        self.db.update_post(item['id'],'youtube',cleanup_checked_at=time.time())
        try:
            account=self.engine.auth.authorized('youtube',receipt['account_id'])
            status=youtube_status(account,receipt['remote_id']);self.db.update_post(item['id'],'youtube',**status)
            if status.get('actual_privacy')=='private' and (status.get('processing_status')=='succeeded' or status.get('upload_status')=='processed'):
                self.db.update_post(item['id'],'youtube',state='uploaded')
                from clip_cleanup import archive_sent
                archive_sent(self.engine,self.db,self.data,job,self.db.get(item['id']),self.db.receipt(item['id'],'youtube'))
        except Exception as exc:self.db.update_post(item['id'],'youtube',cleanup_warning=str(exc) if isinstance(exc,ValueError) else 'Confirmação pendente; arquivos locais preservados.')
    def describe(self,job):
        if job.get('state')=='recovered':return {'deleted':True}
        if not job.get('creator_id'):return {}
        try:item=self.db.get(job['creator_id'])
        except ValueError:return {'deleted':True}
        if item.get('state')=='rejected':
            from clip_cleanup import reject_and_purge
            try:reject_and_purge(self.engine,self.db,self.data,job,item);return {'deleted':True}
            except ValueError:return {'deleted':True}
        receipt=self.db.receipt(item['id'],'youtube');self.sync_sent(job,item,receipt)
        item=self.db.get(item['id']);receipt=self.db.receipt(item['id'],'youtube')
        return {'title':item.get('title'),'description':item.get('description'),'hashtags':item.get('hashtags',[]),'titleOptions':item.get('title_options',[]),'thumbnailOptions':[],'selectedThumbnail':None,'bannerApplied':bool(item.get('channel_outro_applied')),'creatorState':item['state'],'revision':item['revision'],'post':({k:receipt.get(k) for k in ('state','remote_id','error','requested_privacy','actual_privacy','processing_status','upload_status','local_cleaned','cleanup_warning')} if receipt else None)}
    def action(self,body):
        item=self.item(body.get('id'));action=body.get('action');identifier=item['id']
        if action=='banner':
            import final_banner
            prepared=final_banner.prepare(self,self.engine,body['id'])
            self.engine.journal.update(body['id'],'rendering',message='Adicionando banner ao corte final…',progress=5)
            def apply_banner():
                try:
                    final_banner.render(self,self.engine,body['id'],prepared)
                except Exception as exc:
                    self.engine.journal.update(body['id'],'ready',output=str(prepared[1].resolve()),progress=100,message='Não foi possível aplicar o banner. A prévia anterior foi preservada; tente novamente.',failure_type=type(exc).__name__)
            try:
                self.pool.submit(apply_banner)
            except Exception:
                self.engine.journal.update(body['id'],'ready',output=str(prepared[1].resolve()),progress=100,message='O motor não aceitou o banner. A prévia anterior foi preservada.')
                raise ValueError('O motor não aceitou o banner. A prévia anterior foi preservada.')
            return {'ok':True,'queued':True}
        if action in ('generate_thumbnails','thumbnail'):
            raise ValueError('O gerador automático de três capas foi removido. A thumbnail atual foi preservada.')
        if action=='restore':self.db.restore_rejected(identifier,item['revision']);return {'ok':True}
        if action=='reject':
            from clip_cleanup import reject_and_purge
            job=next(j for j in self.engine.journal.list() if j['id']==body['id'])
            reject_and_purge(self.engine,self.db,self.data,job,item);return {'ok':True,'deleted':True}
        title=str(body.get('title') or item['title']).strip()[:100];description=description_with_promotion(body.get('description') if 'description' in body else item.get('description',''))
        if self.db.receipt(identifier,'youtube'):raise ValueError('Já existe um envio para esta versão. Confira antes de tentar novamente.')
        if title!=item['title'] or description!=item.get('description',''):
            item=self.db.update(identifier,{'title':title,'description':description},edit=True,expected=item['revision'])
        path=self.data/item['output'];thumb=self.data/item['thumbnail'] if item.get('thumbnail') else self.data/'items'/identifier/'thumbnail.jpg'
        if action=='approve':self.db.approve(identifier,item['revision'],media.digest(path));return {'ok':True}
        if action!='send':raise ValueError('Ação inválida.')
        account_id=body.get('account_id');self.engine.auth.verify('youtube',account_id);account=self.engine.auth.authorized('youtube',account_id)
        options=prepare_private(self.db,identifier,item['revision'],account,account_id,path,body.get('reviewed') is True,body.get('consent') is True)
        def send():
            try:
                fresh=self.engine.auth.authorized('youtube',options['account_id'])
                if fresh['info']['id']!=options['account_id']:raise ValueError('A conta de destino mudou. Nenhum envio iniciado.')
                publish_youtube(fresh,self.db.get(identifier),path,thumb,'private',lambda **v:self.db.update_post(identifier,'youtube',**v))
                job=next(j for j in self.engine.journal.list() if j['id']==body['id'])
                self.sync_sent(job,self.db.get(identifier),self.db.receipt(identifier,'youtube'))
            except YouTubeUploadRefused as exc:self.db.update_post(identifier,'youtube',state='refused',error=str(exc),youtube_reason=exc.reason,youtube_status=exc.status)
            except Exception as exc:self.db.update_post(identifier,'youtube',state='uncertain',error=str(exc) if isinstance(exc,ValueError) else 'Confira o YouTube antes de reenviar; a resposta foi interrompida.')
        self.pool.submit(send);return {'ok':True,'queued':True,'privacy':'private'}
