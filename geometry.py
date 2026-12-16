"""Геометрические проверки. Все координаты передаются в метрах."""
from collections import defaultdict, deque
import numpy as np

TOL = 0.001  # сетка совпадения концов: 1 мм
DOOR_TOL = 0.03  # допуск маркера проёма: 3 см
ANGLE_TOL = 1.0


def metrics(points):
    """Вершины Nx3, векторизованные площадь, центроид и рамка XY."""
    p = np.asarray(points, dtype=float)
    if p.shape[1] == 2:
        p = np.column_stack((p, np.zeros(len(p))))
    xy = p[:, :2] - p[0, :2]
    q = np.roll(xy, -1, axis=0)
    cross = xy[:, 0]*q[:, 1] - xy[:, 1]*q[:, 0]
    signed = float(cross.sum())
    center = (np.sum((xy+q)*cross[:,None],axis=0)/(3*signed) if abs(signed)>1e-12 else xy.mean(axis=0)) + p[0,:2]
    return abs(signed)/2, center.tolist(), [p.min(axis=0).tolist(), p.max(axis=0).tolist()]


def area(points):
    return metrics(points)[0]


def dimensions(points):
    """Габариты вдоль самой длинной стороны, а не мировых осей."""
    p = np.asarray(points, dtype=float)
    edges = np.roll(p, -1, axis=0) - p
    lengths = np.linalg.norm(edges, axis=1)
    u = edges[np.argmax(lengths)] / lengths.max()
    v = np.array([-u[1], u[0]])
    spans = np.ptp((p-p[0]) @ np.column_stack((u, v)), axis=0)
    return sorted(map(float, spans))


def contains(points, point):
    p = np.asarray(points); q = np.roll(p, -1, axis=0)
    x, y = point
    with np.errstate(divide='ignore', invalid='ignore'):
        cross = ((p[:, 1] > y) != (q[:, 1] > y)) & (x < (q[:, 0]-p[:, 0])*(y-p[:, 1])/(q[:, 1]-p[:, 1])+p[:, 0])
    return bool(np.count_nonzero(cross) % 2)


def on_boundary(points, point, tolerance=DOOR_TOL):
    p = np.asarray(points); q = np.roll(p, -1, axis=0)
    v = q-p; d = np.asarray(point)-p
    denom = np.einsum('ij,ij->i', v, v)
    t = np.clip(np.divide(np.einsum('ij,ij->i', d,v),denom,out=np.zeros_like(denom),where=denom>0),0,1)
    return bool(np.any(np.linalg.norm(d-t[:,None]*v,axis=1) <= tolerance))


def duplicate_segments(walls):
    """Векторизованное сравнение неориентированных отрезков по сетке 1 мм."""
    if not len(walls):
        return [], np.empty(0, dtype=int)
    a = np.rint(walls / TOL).astype(np.int64)
    swap = (a[:,0,0] > a[:,1,0]) | ((a[:,0,0] == a[:,1,0]) & (a[:,0,1] > a[:,1,1]))
    a[swap] = a[swap, ::-1]
    _, first, inv, counts = np.unique(a.reshape(-1,4),axis=0,return_index=True,return_inverse=True,return_counts=True)
    groups = defaultdict(list)
    for i, g in enumerate(inv):
        if counts[g] > 1:
            groups[int(g)].append(i)
    return list(groups.values()), np.sort(first)


def wall_angles(walls, indices, tolerance=ANGLE_TOL):
    """Группировка стыков, пакетное матричное сравнение направлений."""
    if not len(indices): return [], False
    ends = np.rint(walls[indices]/TOL).astype(np.int64)
    joints = defaultdict(list)
    for k,i in enumerate(indices):
        for side in (0,1): joints[tuple(ends[k,side])].append((int(i), side))
    pairs=[]; locations=[]; truncated=False
    for joint, incident in joints.items():
        if len(incident)>64: truncated=True; continue
        for a in range(len(incident)):
            for b in range(a+1,len(incident)):
                pairs.append((*incident[a],*incident[b])); locations.append(joint)
    errors=[]
    for start in range(0,len(pairs),65536):
        a,sa,b,sb=np.asarray(pairs[start:start+65536],dtype=int).T
        u=walls[a,1-sa]-walls[a,sa]; v=walls[b,1-sb]-walls[b,sb]
        dots=np.einsum('ij,ij->i',u,v)/(np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1))
        angles=np.degrees(np.arccos(np.clip(dots,-1,1)))
        delta=np.abs(angles-np.rint(angles/90)*90)
        for k in np.flatnonzero(delta>tolerance):
            errors.append({'walls':[int(a[k]+1),int(b[k]+1)],'angle':round(float(angles[k]),2),'point':[float(x*TOL) for x in locations[start+k]]})
    return errors,truncated


def overlapping_segments(walls, indices):
    """Поиск частичных наложений: индекс по направлению и смещению прямой,
    затем матричные расстояния и перекрытие проекций в ограниченных блоках.
    Допуск расстояния 1 мм; угловой допуск для наложения около 0.006°.
    """
    if len(indices)<2: return []
    w=walls[indices]; d=w[:,1]-w[:,0]; lens=np.linalg.norm(d,axis=1)
    angle=np.mod(np.arctan2(d[:,1],d[:,0]),np.pi)
    angle=np.where(angle>np.pi-1e-4,angle-np.pi,angle)
    u=np.column_stack((np.cos(angle),np.sin(angle))); n=np.column_stack((-u[:,1],u[:,0]))
    offset=np.einsum('ij,ij->i',w[:,0],n)
    projection=np.einsum('ijk,ik->ij',w,u); lo=projection.min(axis=1); hi=projection.max(axis=1)
    # Пространственный индекс: соседи по корзинам тоже проверяются.
    keys=np.column_stack((np.floor(angle/1e-4),np.floor(offset/TOL))).astype(np.int64)
    buckets=defaultdict(list)
    for i,k in enumerate(keys): buckets[tuple(k)].append(i)
    result=[]
    for key, group in buckets.items():
        candidates=[]
        for da in (-1,0,1):
            for db in (-1,0,1): candidates.extend(buckets.get((key[0]+da,key[1]+db),[]))
        candidates=np.asarray(candidates,dtype=int)
        # Сортировка проекций исключает непересекающиеся отрезки до матричного расчёта.
        order=np.argsort(lo[candidates]); candidates=candidates[order]; starts=lo[candidates]
        if len(candidates)==1: continue
        for i in group:
            j=candidates[:np.searchsorted(starts,hi[i]-TOL,side='left')]
            j=j[(j>i)&(hi[j]>lo[i]+TOL)]
            for k in range(0,len(j),4096):
                jj=j[k:k+4096]
                rel=w[jj]-w[i,0]; distance=np.abs(rel@n[i]).max(axis=1)
                proj=rel@u[i]; overlap=np.minimum(lens[i],proj.max(axis=1))-np.maximum(0,proj.min(axis=1)) if np.dot(d[i],u[i])>0 else np.minimum(0,proj.max(axis=1))-np.maximum(-lens[i],proj.min(axis=1))
                for other in jj[(distance<=TOL)&(overlap>TOL)&(np.abs(angle[jj]-angle[i])<=1e-4)]: result.append([int(indices[i]),int(indices[other])])
    return result


def connectivity(rooms, doors):
    """Маркер двери — отрезок, середина которого лежит на границе комнат."""
    ids=[r['id'] for r in rooms]; positions={rid:i for i,rid in enumerate(ids)}
    adjacency=np.zeros((len(ids),len(ids)),dtype=bool); exterior=[]; unmatched=[]; connections=[]
    for d in doors:
        point = np.mean(d['segment'],axis=0)
        touching = [r['id'] for r in rooms if on_boundary(r['points'],point)]
        if len(touching)==2 and not d['entry']:
            a,b=map(positions.get,touching); adjacency[a,b]=adjacency[b,a]=True
            connections.append({'door':d['id'],'rooms':touching})
        elif len(touching)==1:
            exterior.append((touching[0],d['entry']))
        else:
            unmatched.append(d['id'])
    explicit = {r for r,entry in exterior if entry}
    # Без входного маркера допустим единственный наружный проём.
    roots = explicit or ({exterior[0][0]} if len(exterior)==1 else set())
    reached=set(roots); queue=deque(roots)
    while queue:
        for nxt in (ids[i] for i in np.flatnonzero(adjacency[positions[queue.popleft()]])):
            if nxt not in reached: reached.add(nxt); queue.append(nxt)
    isolated=[r['id'] for r in rooms if r['id'] not in reached] if roots else []
    no_door=[r['id'] for r in rooms if not adjacency[positions[r['id']]].any() and not any(r['id']==x for x,_ in exterior)]
    return {'verified':bool(roots),'entry_rooms':sorted(roots),'isolated':isolated,'no_door':no_door,'unmatched_doors':unmatched,'connections':connections,'adjacency':adjacency.astype(np.uint8).tolist(),'room_ids':ids}
