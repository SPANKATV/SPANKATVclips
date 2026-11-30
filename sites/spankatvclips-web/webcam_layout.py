"""Conservative detection for SPANKATV's calibrated bottom-left webcam."""
def select_layout(source, settings):
    import cv2
    from pathlib import Path
    import live_shorts
    result=dict(settings)
    if result.get('framing','').startswith('spanka_face_top'):result['framing']='blur'
    model=Path(live_shorts.__file__).with_name('clipesaovivo')/'yunet.onnx'
    capture=cv2.VideoCapture(str(source))
    regions={'spanka_face_top':(20,505,120,215),'spanka_face_top_wide':(0,512,358,200),'top_left':(0,0,358,200),'top_right':(922,0,358,200),'bottom_right':(922,512,358,200)}
    hits=dict.fromkeys(regions,0);sampled=0;faces_full=[]
    try:
        width=capture.get(cv2.CAP_PROP_FRAME_WIDTH);height=capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        if not height or abs(width/height-16/9)>.03:
            return result,{'detected':False,'reason':'unsupported_aspect'}
        detector=cv2.FaceDetectorYN.create(str(model),'',(320,480),.75)
        count=int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        for index in range(1,8):
            capture.set(cv2.CAP_PROP_POS_FRAMES,index*count//8)
            ok,frame=capture.read()
            if not ok:continue
            sampled+=1
            detector.setInputSize((960,540))
            _,whole=detector.detect(cv2.resize(frame,(960,540)))
            if whole is not None:
                for face in whole:
                    fx,fy,fw,fh=face[:4]
                    if .025<fw/960<.22 and .025<fh/540<.4:faces_full.append((index,float(fx/960),float(fy/540),float(fw/960),float(fh/540)))
            for layout,(x,y,w,h) in regions.items():
                crop=frame[int(height*y/720):int(height*(y+h)/720),int(width*x/1280):int(width*(x+w)/1280)]
                if not crop.size:continue
                size=(320,480) if layout=='spanka_face_top' else (576,320)
                detector.setInputSize(size)
                _,faces=detector.detect(cv2.resize(crop,size))
                if faces is not None:hits[layout]+=1
        selected=max(hits,key=hits.get);detected=sampled>=4 and hits[selected]>=4
        if detected:
            result['framing']=selected if selected.startswith('spanka_face_top') else 'face_top_region'
            x,y,w,h=regions[selected];result['webcam_region']=[x/1280,y/720,w/1280,h/720]
        else:
            # Fallback scans the complete frame and requires a stationary face across samples.
            for _,fx,fy,fw,fh in faces_full:
                cluster=[f for f in faces_full if abs(f[1]-fx)<.035 and abs(f[2]-fy)<.04]
                if len({f[0] for f in cluster})<4:continue
                x=max(0,min(f[1] for f in cluster)-fw*.5);y=max(0,min(f[2] for f in cluster)-fh*.3)
                right=min(1,max(f[1]+f[3] for f in cluster)+fw*.5);bottom=min(1,max(f[2]+f[4] for f in cluster)+fh*.5)
                result.update(framing='face_top_region',webcam_region=[x,y,right-x,bottom-y]);detected=True;selected='full_frame_stationary_face';break
        return result,{'detected':detected,'hits':hits,'samples':sampled,'layout':selected if detected else None}
    except (cv2.error,OSError):
        return result,{'detected':False,'reason':'detector_unavailable'}
    finally:capture.release()
