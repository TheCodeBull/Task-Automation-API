from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.cache import make_task_list_key, get_cached, set_cached, invalidate_user_task_cache
from app.models.models import Task, TaskStatus, User
from app.models.schemas import TaskCreate, TaskUpdate, TaskOut

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = Task(
        title=payload.title,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    invalidate_user_task_cache(current_user.id)
    return task


@router.get("/", response_model=List[TaskOut])
def list_tasks(
    status_filter: Optional[TaskStatus] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    This is the endpoint that actually benefits from caching - it's the
    one people hammer on a dashboard/refresh loop. Cache key is scoped
    per-user + filters so nobody ever sees someone else's cached tasks.
    """
    cache_key = make_task_list_key(current_user.id, status_filter, page, page_size)
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    query = db.query(Task).filter(Task.owner_id == current_user.id, Task.is_deleted == False)

    if status_filter:
        query = query.filter(Task.status == status_filter)

    offset = (page - 1) * page_size
    tasks = query.order_by(Task.created_at.desc()).offset(offset).limit(page_size).all()

    result = [TaskOut.model_validate(t).model_dump() for t in tasks]
    set_cached(cache_key, result)
    return tasks


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_owned_task_or_404(task_id, db, current_user)
    return task


@router.put("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_owned_task_or_404(task_id, db, current_user)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    invalidate_user_task_cache(current_user.id)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _get_owned_task_or_404(task_id, db, current_user)
    # soft delete - keeping the row around instead of actually deleting it,
    # in case we want a "trash/recover" feature later
    task.is_deleted = True
    db.commit()
    invalidate_user_task_cache(current_user.id)


def _get_owned_task_or_404(task_id: int, db: Session, current_user: User) -> Task:
    task = (
        db.query(Task)
        .filter(Task.id == task_id, Task.owner_id == current_user.id, Task.is_deleted == False)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
