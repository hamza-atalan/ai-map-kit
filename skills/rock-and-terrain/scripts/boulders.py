"""own full, worn boulders from nothing (no pack file): planes cut from an ellipsoid, edges melted, one or two broken faces"""
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter as gf
import forms
def boulder(seed,n=64):
    r=np.random.RandomState(seed);ax=np.linspace(-1.35,1.35,n);X,Y,Z=np.meshgrid(ax,ax,ax,indexing='ij');s=np.array([1.,r.uniform(.68,.92),r.uniform(.45,.68)]);p=np.c_[X.ravel(),Y.ravel(),Z.ravel()]
    q=p+.10*np.c_[forms.noise3(p,.9,seed),forms.noise3(p,.9,seed+1),forms.noise3(p,.9,seed+2)];f=1-np.sqrt(((q/s)**2).sum(1));f*=s.min()*1.25
    m=r.randint(8,12);D=r.normal(size=(m,3));D/=np.linalg.norm(D,axis=1)[:,None];d=np.sqrt(((D*s)**2).sum(1))*r.uniform(.58,.88,m);k=26.
    g=np.stack([d[i]-q@D[i] for i in range(m)]+[f]);o=-np.log(np.exp(-k*g).sum(0))/k+.018*forms.noise3(p,.28,seed+5)+.03*forms.noise3(p,.55,seed+6)
    V,F,_,_=marching_cubes(-gf(o.reshape(X.shape),.8),0.);V=V*(ax[1]-ax[0])+ax[0];return V-V.mean(0),F
