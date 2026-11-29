"""Conservative detection for SPANKATV's calibrated bottom-left webcam."""
def select_layout(source, settings):
    import cv2
    from pathlib import Path
    import live_shorts
    result=dict(settings)
    if result.get('framing')=='spanka_face_top':result['framing']='blur'
    model=Path(live_shorts.__file__).with_name('clipesaovivo')/'yunet.onnx'
    capture=cv2.VideoCapture(str(source))
    hits=0;sampled=0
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
            crop=frame[int(height*505/720):,int(width*20/1280):int(width*140/1280)]
            if not crop.size:continue
            sampled+=1
            _,faces=detector.detect(cv2.resize(crop,(320,480)))
            if faces is not None:hits+=1
        detected=sampled>=4 and hits>=4
        if detected:result['framing']='spanka_face_top'
        return result,{'detected':detected,'hits':hits,'samples':sampled,'region':'bottom_left'}
    except (cv2.error,OSError):
        return result,{'detected':False,'reason':'detector_unavailable'}
    finally:capture.release()
