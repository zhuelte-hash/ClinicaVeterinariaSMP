import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { ClinicPolicy, ClinicPolicyService, WEEKDAYS, hoursLabel } from '../../core/services/clinic-policy.service';
import { environment } from '../../../environments/environment';
import { ClinicContactService } from '../../core/services/clinic-contact.service';

@Component({
  selector: 'app-contacto',
  standalone: true,
  imports: [FormsModule, CommonModule],
  template: `
    <div class="relative bg-pet-900 text-white py-14 text-center overflow-hidden">
       @if (photos()[0]; as photo) { <img [src]="imageUrl(photo.url)" alt="" class="absolute inset-0 w-full h-full object-cover opacity-30" /> }
      <div class="relative">
         <h1 class="text-3xl font-extrabold sm:text-4xl">Contacto</h1>
        <p class="mt-2 text-sm text-sky-100"><a href="/" class="hover:underline">Inicio</a> - Contacto</p>
        <div class="flex justify-center gap-2 mt-4">
          @for (photo of photos().slice(1, 4); track photo.url) {
            <img [src]="imageUrl(photo.url)" class="w-16 h-16 rounded-full object-cover border-2 border-white" [alt]="photo.titulo" />
          }
        </div>
      </div>
    </div>

    <div class="max-w-7xl mx-auto px-4 py-12 grid lg:grid-cols-2 gap-10">
      <div>
        <h2 class="text-3xl font-extrabold text-pet-900 mb-4">Contáctanos</h2>
        <div class="space-y-3 text-gray-700 mb-6">
          <p class="flex gap-2 items-center"><span class="w-9 h-9 shrink-0 bg-brand-50 rounded-full flex items-center justify-center">📱</span><span><b>Teléfono:</b> <a [href]="contact.telUrl()" class="inline-flex min-h-11 items-center text-brand-600 hover:underline">{{ contact.displayPhone() }}</a></span></p>
          <p class="flex gap-2 items-center"><span class="w-9 h-9 shrink-0 bg-brand-50 rounded-full flex items-center justify-center">✉️</span><span class="min-w-0 break-words"><b>Correo:</b> <a href="mailto:vamospetshop@gmail.com" class="text-brand-600 hover:underline">vamospetshop@gmail.com</a></span></p>
          <p class="flex gap-2 items-center"><span class="w-9 h-9 shrink-0 bg-brand-50 rounded-full flex items-center justify-center">📍</span><span><b>Dirección:</b> Jr. Quinua N° 178 – Cercado, Ayacucho</span></p>
          <section class="rounded-xl bg-slate-50 p-4" aria-label="Horario de atención">
            <h3 class="font-bold">Horario de atención · Perú</h3>
            @if (policy(); as data) {
              @for (day of data.horarios; track day.dia) { <p class="flex justify-between gap-3 text-sm"><b>{{ days[day.dia] }}</b><span>{{ hours(day) }}</span></p> }
              @if (upcomingExceptions().length) { <h4 class="mt-3 font-bold">Próximas excepciones y feriados</h4> }
              @for (day of upcomingExceptions(); track day.fecha) { <p class="mt-2 text-sm text-amber-800">{{ day.fecha }}: {{ hours(day) }} · {{ day.motivo }}</p> }
            } @else { <p role="status">{{ hoursError() || 'Cargando horarios…' }}</p> }
          </section>
        </div>
        <div class="grid grid-cols-3 gap-3 mb-6" aria-label="Fotografías reales de nuestras instalaciones">
          @for (photo of photos().slice(4, 7); track photo.url) {
            <img [src]="imageUrl(photo.url)" [alt]="photo.titulo" loading="lazy" class="rounded-2xl object-cover h-32 w-full shadow" />
          }
        </div>
      </div>

       <div class="site-card p-6 sm:p-8">
        <h3 class="text-xl font-bold text-pet-900 mb-1">Déjanos un mensaje</h3>
        <p class="text-sm text-gray-500 mb-5">Te respondemos por WhatsApp en minutos.</p>
        <form (ngSubmit)="enviar()" #f="ngForm" class="space-y-4">
           <div class="grid gap-4 sm:grid-cols-2">
             <label class="grid gap-2 text-sm font-semibold text-[#1A1E27]">Tu nombre <span class="sr-only">obligatorio</span><input [(ngModel)]="form.nombre" name="nombre" required autocomplete="name" placeholder="Tu nombre *" class="site-input text-sm" /></label>
             <label class="grid gap-2 text-sm font-semibold text-[#1A1E27]">Celular / WhatsApp <span class="sr-only">obligatorio</span><input [(ngModel)]="form.telefono" name="telefono" type="tel" required autocomplete="tel" placeholder="Celular / WhatsApp *" class="site-input text-sm" /></label>
           </div>
           <label class="grid gap-2 text-sm font-semibold text-[#1A1E27]">Correo electrónico (opcional)<input [(ngModel)]="form.email" name="email" type="email" autocomplete="email" placeholder="Correo electrónico" class="site-input text-sm" /></label>
           <label class="grid gap-2 text-sm font-semibold text-[#1A1E27]">Servicio de interés<select [(ngModel)]="form.servicio" name="servicio" class="site-input bg-white text-sm">
             <option *ngFor="let s of servicios" [value]="s">{{ s }}</option>
           </select></label>
           <label class="grid gap-2 text-sm font-semibold text-[#1A1E27]">Tu mensaje <span class="sr-only">obligatorio</span><textarea [(ngModel)]="form.mensaje" name="mensaje" required rows="4" placeholder="¿Cómo podemos ayudarte? *" class="site-input text-sm"></textarea></label>
           <button type="submit" [disabled]="f.invalid" class="site-button w-full">Enviar por WhatsApp</button>
          <p *ngIf="ok" class="text-green-600 text-sm text-center font-medium">¡Abriendo WhatsApp con tu mensaje...!</p>
        </form>
        <div class="mt-5 flex gap-2 text-xs text-gray-500 justify-center">
          <span class="bg-gray-100 px-3 py-1 rounded-full">Consulta los horarios publicados y la disponibilidad de reservas.</span>
        </div>
      </div>
    </div>
  `,
})
export class ContactoComponent {
  readonly contact = inject(ClinicContactService);
  readonly policy = signal<ClinicPolicy | null>(null);
  readonly photos = computed(() => this.policy()?.galeria ?? []);
  imageUrl(url: string): string { return /^https?:\/\//.test(url) ? url : environment.apiUrl + url; }
  readonly hoursError = signal('');
  readonly days = WEEKDAYS;
  readonly hours = hoursLabel;
  readonly today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Lima' }).format(new Date());
  upcomingExceptions() { return this.policy()?.excepciones.filter(day => day.fecha >= this.today) ?? []; }
  constructor() { inject(ClinicPolicyService).get().subscribe({ next: data => this.policy.set(data), error: () => this.hoursError.set('No se pudo consultar el horario. Intenta recargar la página.') }); }
  servicios = ['Consulta Médica','Consulta a Domicilio','Consulta virtual','Grooming','Hospedaje','Laboratorio','Vacunas','Cirugía','Otro'];
  form = { nombre: '', telefono: '', email: '', servicio: 'Consulta Médica', mensaje: '' };
  ok = false;
  enviar() {
    if (!this.form.nombre || !this.form.telefono || !this.form.mensaje) return;
    const txt = `Hola necesito más información sobre:\n\nNombre: ${this.form.nombre}\nServicio: ${this.form.servicio}\nTel: ${this.form.telefono}\nMensaje: ${this.form.mensaje}`;
    window.open(this.contact.whatsappUrl(txt), '_blank', 'noopener,noreferrer');
    this.ok = true;
  }
}
