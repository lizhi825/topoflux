# -*- coding: utf-8 -*-
"""LZH-TOS 二维结构-热联合拓扑优化核心。"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional
import time
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve


@dataclass
class TopologyProblem:
    """结构与热场共用的二维设计域，所有长度均按单元边长归一化。"""
    nx: int
    ny: int
    design_mask: np.ndarray
    solid_mask: np.ndarray
    void_mask: np.ndarray
    fixed_dofs: np.ndarray
    loads: np.ndarray
    cold_nodes: np.ndarray
    heat_source: np.ndarray
    thermal_h: float = 0.12
    thermal_k_min: float = 1.0e-4
    structural_e_min: float = 1.0e-6
    structural_nu: float = 0.30
    description: str = ""

    def __post_init__(self):
        shape = (self.nx, self.ny)
        for key in ("design_mask", "solid_mask", "void_mask", "heat_source"):
            value = np.asarray(getattr(self, key))
            if value.shape != shape:
                raise ValueError(f"{key} 必须为 {shape}，实际为 {value.shape}")
            setattr(self, key, value.astype(bool) if key.endswith("mask") else value.astype(float))
        if np.any(self.design_mask & (self.solid_mask | self.void_mask)) or np.any(self.solid_mask & self.void_mask):
            raise ValueError("设计、实体及空区掩码应互斥")
        self.fixed_dofs = np.unique(np.asarray(self.fixed_dofs, dtype=np.int64).ravel())
        self.cold_nodes = np.unique(np.asarray(self.cold_nodes, dtype=np.int64).ravel())
        self.loads = np.asarray(self.loads, dtype=float)
        if self.loads.ndim == 1:
            self.loads = self.loads[:, None]
        ndof = 2 * (self.nx + 1) * (self.ny + 1)
        if self.loads.shape[0] != ndof:
            raise ValueError(f"loads 第一维应为 {ndof}")
        if self.heat_source.min() < 0 or not np.isfinite(self.heat_source).all():
            raise ValueError("heat_source 必须为非负有限值")

    @property
    def ne(self): return self.nx * self.ny

    @property
    def nn(self): return (self.nx + 1) * (self.ny + 1)

    @property
    def n_design(self): return int(self.design_mask.sum())

    @classmethod
    def cantilever_hot(cls, nx=48, ny=28, multi_load=True, support_width=2):
        if nx < 6 or ny < 6:
            raise ValueError("nx、ny 至少为 6")
        sw = max(1, min(int(support_width), nx // 3))
        solid = np.zeros((nx, ny), bool)
        solid[:sw, :] = True
        solid[:, :1] = True
        solid[:, -1:] = True
        design = ~solid
        left = np.arange(ny + 1, dtype=np.int64)
        loads = np.zeros((2 * (nx + 1) * (ny + 1), 2 if multi_load else 1))
        mid = nx * (ny + 1) + ny // 2
        loads[2 * mid + 1, 0] = -1.0
        if multi_load:
            upper = nx * (ny + 1) + int(.72 * ny)
            loads[2 * upper, 1], loads[2 * upper + 1, 1] = .35, -.55
        q = np.zeros((nx, ny))
        q[max(2, int(.68 * nx)):max(3, int(.82 * nx)), int(.18 * ny):int(.38 * ny)] = 1
        q[max(2, int(.68 * nx)):max(3, int(.82 * nx)), int(.62 * ny):int(.82 * ny)] = .75
        if q.sum() == 0: q[-2:, ny // 2] = 1
        q /= q.sum()
        return cls(nx, ny, design, solid, np.zeros_like(solid), np.r_[2*left, 2*left+1], loads,
                   left, q, description="左端固定冷却、多载荷悬臂和双热源")


@dataclass
class OptimizationResult:
    density: np.ndarray
    temperature: np.ndarray
    displacement: np.ndarray
    history: List[Dict[str, float]]
    metrics: Dict[str, float]
    elapsed_s: float


class _Grid:
    def __init__(self, p):
        ii, jj = np.meshgrid(np.arange(p.nx), np.arange(p.ny), indexing="ij")
        n = ii.ravel()*(p.ny+1) + jj.ravel()
        self.nodes = np.stack((n, n+1, n+p.ny+2, n+p.ny+1), axis=1)
        self.s_dofs = np.stack((2*self.nodes, 2*self.nodes+1), axis=2).reshape(-1, 8)
        self.nx, self.ny, self.ne, self.nn = p.nx, p.ny, p.ne, p.nn
        self.ndof = 2*self.nn
        self.s_rows = np.repeat(self.s_dofs, 8, axis=1).ravel()
        self.s_cols = np.tile(self.s_dofs, (1, 8)).ravel()
        self.t_rows = np.repeat(self.nodes, 4, axis=1).ravel()
        self.t_cols = np.tile(self.nodes, (1, 4)).ravel()


def _element_matrices(nu):
    gp, signs = 1/np.sqrt(3.), np.array([[-1,-1],[-1,1],[1,1],[1,-1]], float)
    dmat = np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]], float)/(1-nu*nu)
    ke, kt = np.zeros((8,8)), np.zeros((4,4))
    for xi in (-gp,gp):
        for eta in (-gp,gp):
            d = .5*np.column_stack((signs[:,0]*(1+signs[:,1]*eta),(1+signs[:,0]*xi)*signs[:,1]))
            d *= 2
            b = np.zeros((3,8)); b[0,0::2]=d[:,0]; b[1,1::2]=d[:,1]
            b[2,0::2]=d[:,1]; b[2,1::2]=d[:,0]
            ke += b.T@dmat@b*.25; kt += d@d.T*.25
    return (ke+ke.T)*.5, (kt+kt.T)*.5


class _DensityFilter:
    def __init__(self, p, radius):
        if radius < .5: raise ValueError("filter_radius 至少为 0.5")
        self.p, self.radius = p, float(radius)
        self.design_flat = np.flatnonzero(p.design_mask.ravel())
        dmap = -np.ones(p.ne, int); dmap[self.design_flat] = np.arange(self.design_flat.size)
        ids = np.arange(p.ne).reshape(p.nx,p.ny); rows=[]; cols=[]; vals=[]
        for dx in range(-int(np.ceil(radius)),int(np.ceil(radius))+1):
            for dy in range(-int(np.ceil(radius)),int(np.ceil(radius))+1):
                w = radius-np.hypot(dx,dy)
                if w < 0: continue
                i0,i1=max(0,-dx),min(p.nx,p.nx-dx); j0,j1=max(0,-dy),min(p.ny,p.ny-dy)
                r=dmap[ids[i0:i1,j0:j1].ravel()]; c=dmap[ids[i0+dx:i1+dx,j0+dy:j1+dy].ravel()]
                ok=(r>=0)&(c>=0)
                if np.any(ok):
                    rows.append(r[ok]); cols.append(c[ok]); vals.append(np.full(ok.sum(),w))
        if not rows: raise ValueError("design_mask 没有设计单元")
        h=sparse.coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(self.design_flat.size,)*2).tocsr()
        sums=np.maximum(np.asarray(h.sum(axis=1)).ravel(),1e-12)
        self.h=sparse.diags(1/sums)@h; self.ht=self.h.T.tocsc()

    def forward(self,x): return np.asarray(self.h@x).ravel()
    def backward(self,g): return np.asarray(self.ht@g).ravel()


def _project(y,beta,eta):
    den=np.tanh(beta*eta)+np.tanh(beta*(1-eta)); t=np.tanh(beta*(y-eta))
    return (np.tanh(beta*eta)+t)/den, beta*(1-t*t)/den


def _volume_eta(y,beta,target):
    lo,hi=.001,.999
    for _ in range(45):
        eta=(lo+hi)/2
        if _project(y,beta,eta)[0].mean()>target: lo=eta
        else: hi=eta
    return (lo+hi)/2


def _neighbor_exposure(rho):
    nx,ny=rho.shape; out=np.zeros_like(rho)
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        shifted=np.ones_like(rho); i0,i1=max(0,-dx),min(nx,nx-dx); j0,j1=max(0,-dy),min(ny,ny-dy)
        shifted[i0:i1,j0:j1]=1-rho[i0+dx:i1+dx,j0+dy:j1+dy]; out+=shifted
    return out/4


class CoupledOptimizer:
    def __init__(self,problem,volume_fraction=.35,filter_radius=2.,structural_weight=.55,thermal_weight=.45,
                 iterations=60,penalty_start=1.,penalty_end=3.,beta_start=1.,beta_end=8.,move=.12,tolerance=2e-3):
        if not .02<=volume_fraction<=.95: raise ValueError("volume_fraction 应在 0.02~0.95")
        if structural_weight<0 or thermal_weight<0 or structural_weight+thermal_weight<=0: raise ValueError("至少一个目标权重大于 0")
        if iterations<1: raise ValueError("iterations 必须为正")
        self.p,self.vf=problem,float(volume_fraction); w=structural_weight+thermal_weight
        self.ws,self.wt=structural_weight/w,thermal_weight/w
        self.filter,self.grid=_DensityFilter(problem,filter_radius),_Grid(problem)
        self.ke,self.kt=_element_matrices(problem.structural_nu)
        self.iterations,self.p0,self.p1=int(iterations),float(penalty_start),float(penalty_end)
        self.b0,self.b1=float(beta_start),float(beta_end); self.move=float(np.clip(move,.01,.5)); self.tolerance=float(tolerance)
        self.free_s=np.setdiff1d(np.arange(self.grid.ndof),problem.fixed_dofs)
        self.free_t=np.setdiff1d(np.arange(self.grid.nn),problem.cold_nodes)

    def _state_density(self,x,beta):
        y=self.filter.forward(x); eta=_volume_eta(y,beta,self.vf); rd,dp=_project(y,beta,eta)
        rho=np.zeros(self.p.ne); rho[self.filter.design_flat]=rd; rho[self.p.solid_mask.ravel()]=1; rho[self.p.void_mask.ravel()]=0
        return rho.reshape(self.p.nx,self.p.ny),rd,dp,eta

    def _structural(self,rho,penalty):
        g=self.grid; r=rho.ravel(); stiffness=self.p.structural_e_min+(1-self.p.structural_e_min)*r**penalty
        vals=(self.ke.ravel()[None,:]*stiffness[:,None]).ravel()
        k=sparse.coo_matrix((vals,(g.s_rows,g.s_cols)),shape=(g.ndof,g.ndof)).tocsr()
        uf=spsolve(k[self.free_s][:,self.free_s].tocsc(),self.p.loads[self.free_s])
        if uf.ndim==1: uf=uf[:,None]
        u=np.zeros((g.ndof,self.p.loads.shape[1])); u[self.free_s]=uf
        ue=u[g.s_dofs]; ce=np.einsum("eic,ij,ejc->ce",ue,self.ke,ue).sum(axis=0)
        c=float(stiffness@ce)
        grad=-penalty*(1-self.p.structural_e_min)*np.maximum(r,1e-6)**(penalty-1)*ce
        return c,grad.reshape(rho.shape),u

    def _thermal(self,rho,penalty):
        g,p=self.grid,self.p; r=rho.ravel(); conductivity=p.thermal_k_min+(1-p.thermal_k_min)*r**penalty
        vals=(self.kt[None,:,:]*conductivity[:,None,None]).ravel()
        k=sparse.coo_matrix((vals,(g.t_rows,g.t_cols)),shape=(g.nn,g.nn)).tocsr()
        sink=p.thermal_h*(.08+_neighbor_exposure(rho).ravel())
        kd=sparse.coo_matrix((np.repeat(sink/4,4),(g.nodes.ravel(),g.nodes.ravel())),shape=(g.nn,g.nn)).tocsr()
        k=k+kd; q=np.zeros(g.nn); np.add.at(q,g.nodes.ravel(),np.repeat(p.heat_source.ravel()/4,4))
        t=np.zeros(g.nn); t[self.free_t]=spsolve(k[self.free_t][:,self.free_t].tocsc(),q[self.free_t])
        te=t[g.nodes]; objective=float(q@t); energy=np.einsum("ei,ij,ej->e",te,self.kt,te)
        grad=-penalty*(1-p.thermal_k_min)*np.maximum(r,1e-6)**(penalty-1)*energy
        gsink=-.25*np.sum(te*te,axis=1); ids=np.arange(p.ne).reshape(p.nx,p.ny)
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            i0,i1=max(0,-dx),min(p.nx,p.nx-dx); j0,j1=max(0,-dy),min(p.ny,p.ny-dy)
            src=ids[i0:i1,j0:j1].ravel(); dst=ids[i0+dx:i1+dx,j0+dy:j1+dy].ravel()
            np.add.at(grad,dst,gsink[src]*(-p.thermal_h/4))
            edge=ids[0,:] if dx==1 else ids[-1,:] if dx==-1 else ids[:,0] if dy==1 else ids[:,-1]
            np.add.at(grad,edge,gsink[edge]*(-p.thermal_h/4))
        return objective,grad.reshape(rho.shape),t.reshape(p.nx+1,p.ny+1)

    def _oc_update(self,x,benefit):
        """兼容入口：以单元体积相同为条件的 OC 乘子二分。"""
        return self._oc_volume_update(x,benefit,np.ones_like(x))

    def _oc_volume_update(self,x,benefit,dvol):
        benefit=np.maximum(np.asarray(benefit),1e-18); dvol=np.maximum(np.asarray(dvol),1e-18)
        lo=max(float(np.min(benefit/dvol))*1e-4,1e-24); hi=max(float(np.max(benefit/dvol))*1e4,1e-18)
        lower,upper=np.maximum(.001,x-self.move),np.minimum(1.,x+self.move)
        for _ in range(65):
            lam=(lo+hi)/2; trial=np.clip(x*np.sqrt(benefit/(lam*dvol)),lower,upper)
            if trial.mean()>self.vf: lo=lam
            else: hi=lam
        return trial

    def run(self,initial_density:Optional[np.ndarray]=None):
        start=time.perf_counter()
        if initial_density is None: x=np.full(self.p.n_design,self.vf)
        else:
            a=np.asarray(initial_density,float)
            if a.shape==(self.p.nx,self.p.ny): x=a.ravel()[self.filter.design_flat].copy()
            elif a.size==self.p.n_design: x=a.ravel().copy()
            else: raise ValueError("initial_density 形状不匹配")
            x=np.clip(x,.001,1.)
        history=[]; c0=j0=None
        for it in range(self.iterations):
            f=it/max(1,self.iterations-1); penalty=self.p0+f*(self.p1-self.p0); beta=self.b0+f*(self.b1-self.b0)
            rho,rd,dproj,eta=self._state_density(x,beta); c,gc,u=self._structural(rho,penalty); j,gj,temp=self._thermal(rho,penalty)
            if c0 is None: c0,j0=max(c,1e-14),max(j,1e-14)
            gd=self.filter.design_flat
            grad=self.ws*gc.ravel()[gd]/c0+self.wt*gj.ravel()[gd]/j0
            positive=np.maximum(-grad,0.); floor=max(float(positive.max())*1e-8,1e-14)
            benefit=self.filter.backward(np.maximum(positive,floor)*dproj)
            # 投影后物理体积约束直接闭环二分，避免滤波边界误差累积。
            lo=max(float(benefit.min())*1e-5,1e-24); hi=max(float(benefit.max())*1e5,1e-18)
            lower,upper=np.maximum(.001,x-self.move),np.minimum(1.,x+self.move)
            for _ in range(65):
                lam=(lo+hi)/2
                trial=np.clip(x*np.sqrt(benefit/max(lam,1e-24)),lower,upper)
                volume=_project(self.filter.forward(trial),beta,eta)[0].mean()
                if volume>self.vf: lo=lam
                else: hi=lam
            change=float(np.max(np.abs(trial-x))); x=trial
            history.append({"iteration":float(it+1),"compliance":float(c),"thermal_objective":float(j),
                "combined_objective":float(self.ws*c/c0+self.wt*j/j0),"volume_fraction":float(rd.mean()),
                "gray_fraction":float(np.mean(4*rd*(1-rd))),"temperature_max":float(temp.max()),
                "temperature_mean":float(temp.mean()),"change":change,"penalty":float(penalty),
                "projection_beta":float(beta),"projection_eta":float(eta)})
            if change<self.tolerance and it>=8: break
        elapsed=time.perf_counter()-start; metrics=dict(history[-1]); metrics.update({"iterations":float(len(history)),"elapsed_s":float(elapsed),"design_cells":float(self.p.n_design),"structural_weight":self.ws,"thermal_weight":self.wt})
        return OptimizationResult(rho,temp,u,history,metrics,elapsed)


def optimize_cantilever(**kwargs):
    keys={"nx","ny","multi_load","support_width"}; pk={k:kwargs.pop(k) for k in list(kwargs) if k in keys}
    return CoupledOptimizer(TopologyProblem.cantilever_hot(**pk),**kwargs).run()


__all__=["TopologyProblem","CoupledOptimizer","OptimizationResult","optimize_cantilever"]
