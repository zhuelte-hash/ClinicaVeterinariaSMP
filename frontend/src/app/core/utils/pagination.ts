import { HttpResponse } from '@angular/common/http';

export const PAGE_SIZE = 20;
export interface Page<T> { items: T[]; total: number; page: number; size: number; }

export function readPage<T>(response: HttpResponse<T[]>, page: number): Page<T> {
  const items = response.body ?? [];
  return { items, total: Number(response.headers.get('X-Total-Count') ?? items.length),
    page, size: Number(response.headers.get('X-Page-Size') ?? PAGE_SIZE) };
}
