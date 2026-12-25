import numpy as np,cv2,mediapipe as mp,sys
from mediapipe.tasks import python as P;from mediapipe.tasks.python import vision as V
det=V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=P.BaseOptions(model_asset_path='/tmp/w/face.task')))
def lm(path):
    im=cv2.imread(path)[...,::-1].copy();r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=im));h,w=im.shape[:2]
    return np.array([[p.x*w,p.y*h,p.z*w] for p in r.face_landmarks[0]]) if r.face_landmarks else None
if __name__=='__main__':
    for f in sys.argv[1:]:
        L=lm(f);print(f,None if L is None else L.shape)
        if L is not None:
            np.save(f.replace('.png','_lm.npy'),L);im=cv2.imread(f)
            for p in L:cv2.circle(im,(int(p[0]),int(p[1])),1,(0,255,0),-1)
            cv2.imwrite(f.replace('.png','_lm.png'),im)
