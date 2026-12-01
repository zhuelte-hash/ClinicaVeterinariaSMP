import { Dialog } from '@angular/cdk/dialog';
import { Component, computed, DestroyRef, inject, input, output } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Router } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { ClinicContactService } from '../../core/services/clinic-contact.service';

import { ManualInboxComponent } from './manual-inbox.component';
import { ManualContext, ManualInboxResult } from './manual-messaging.models';
import { MESSAGING_DIALOG } from './messaging-dialog.config';
export type { ManualContext } from './manual-messaging.models';

@Component({ selector: 'app-manual-communications-link', standalone: true, template: `
  @if (enabled()) { <a [href]="href()" (click)="open($event)" aria-haspopup="dialog" class="inline-flex items-center rounded-xl border border-teal-300 bg-white px-3 py-2 text-sm font-bold text-teal-800">{{ label() }}</a> }
` })
export class ManualCommunicationsLinkComponent {
  private readonly auth = inject(AuthService);
  private readonly contact = inject(ClinicContactService);
  private readonly dialog = inject(Dialog);
  private readonly router = inject(Router);
  private readonly destroy = inject(DestroyRef);
  readonly tipo = input<ManualContext>();
  readonly referencia = input<number>();
  readonly evento = input('');
  readonly label = input('Ver WhatsApp');
  readonly updated = output<void>();
  readonly path = computed(() => ({ administrador: '/admin/comunicaciones', veterinario: '/veterinario/comunicaciones', cajero: '/caja/comunicaciones' } as Record<string, string>)[this.auth.currentUser()?.tipo || '']);
  readonly enabled = computed(() => this.contact.contact().modo_whatsapp === 'manual' && !!this.path() && this.auth.can(this.auth.isAdmin() ? 'usuarios' : this.auth.isCashier() ? 'ventas' : 'historias_clinicas'));
  readonly params = computed(() => ({ ...(this.tipo() && this.referencia() ? { tipo: this.tipo(), referencia: this.referencia() } : {}), ...(this.evento() ? { evento: this.evento() } : {}) }));
  readonly href = computed(() => this.router.serializeUrl(this.router.createUrlTree([this.path()], { queryParams: this.params() })));
  open(event: MouseEvent): void {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    this.dialog.open<ManualInboxResult>(ManualInboxComponent, {
      ...MESSAGING_DIALOG, width: '68rem', data: this.params(), ariaLabel: this.label(),
    }).closed.pipe(takeUntilDestroyed(this.destroy)).subscribe(() => this.updated.emit());
  }
}
