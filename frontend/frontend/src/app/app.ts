
import {
  Component,
  signal,
  inject,
  PLATFORM_ID
} from '@angular/core';

import { isPlatformBrowser } from '@angular/common';
import { MarkdownComponent } from 'ngx-markdown';
import { finalize } from 'rxjs';

import {
  Travel,
  TravelResponse
} from './services/travel';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    MarkdownComponent
  ],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  private readonly travelService = inject(Travel);
  private readonly platformId = inject(PLATFORM_ID);

  protected readonly appName = 'NexusAI';

  protected readonly isLoading = signal(false);
  protected readonly userQuery = signal('');

  protected readonly result = signal<TravelResponse | null>(null);
  protected readonly error = signal('');
  protected readonly notice = signal('');

  protected readonly quickPrompts = [
    {
      label: 'Japan Trip',
      query: 'Plan a complete 7-day Japan trip from Lahore, Pakistan for 2 adults, including flights, hotels, sightseeing and estimated budget.'
    },
    {
      label: 'Dubai Trip',
      query: 'Plan a 5-day Dubai trip from Lahore, Pakistan for 2 adults with flights, hotels, sightseeing and budget estimates.'
    },
    {
      label: 'Thailand Trip',
      query: 'Plan a 7-day Thailand trip from Lahore, Pakistan with affordable hotels, flights, activities and estimated expenses.'
    },
    {
      label: 'Global Flights',
      query: 'Give me an overview of global live flight information. Clearly explain the limitations of the available flight data.'
    }
  ];

  protected formatResearch(value: unknown): string {
    if (typeof value === 'string') {
      return value;
    }

    return '```json\n' +
      JSON.stringify(value, null, 2) +
      '\n```';
  }

  protected updateQuery(event: Event): void {
    const target = event.target as HTMLTextAreaElement;
    this.userQuery.set(target.value);
  }

  protected setPrompt(query: string): void {
    this.userQuery.set(query);
    this.error.set('');
    this.notice.set('');
  }

  protected generateTravelPlan(): void {
    const message = this.userQuery().trim();

    if (!message || this.isLoading()) {
      return;
    }

    this.isLoading.set(true);
    this.error.set('');
    this.notice.set('');
    this.result.set(null);

    this.travelService
      .generateTravelPlan({ message })
      .pipe(
        finalize(() => this.isLoading.set(false))
      )
      .subscribe({
        next: (response) => {
          this.result.set(response);

          setTimeout(() => {
            if (isPlatformBrowser(this.platformId)) {
              document.getElementById('resultSection')
                ?.scrollIntoView({
                  behavior: 'smooth',
                  block: 'start'
                });
            }
          }, 100);
        },

        error: (err) => {
          console.error('Travel API Error:', err);

          this.error.set(
            err.error?.detail ||
            'Unable to generate your travel plan. Please check that the backend is running.'
          );
        }
      });
  }

  protected async copyResult(): Promise<void> {
    if (!isPlatformBrowser(this.platformId)) {
      return;
    }

    const response = this.result();

    if (!response) {
      return;
    }

    try {
      await navigator.clipboard.writeText(response.answer);
      this.notice.set('Travel plan copied successfully.');
    } catch (error) {
      console.error('Copy Error:', error);
      this.notice.set('Unable to copy. Please copy the text manually.');
    }
  }

  protected async downloadPDF(): Promise<void> {
    if (!isPlatformBrowser(this.platformId)) {
      return;
    }

    const element = document.getElementById('pdfContent');

    if (!element || !this.result()) {
      return;
    }

    try {
      // Load html2pdf only inside the browser.
      const module = await import('html2pdf.js');
      const html2pdf = module.default;

      const options = {
        margin: [10, 10, 10, 10],
        filename: 'NexusAI-Travel-Plan.pdf',
        image: {
          type: 'jpeg',
          quality: 0.98
        },
        html2canvas: {
          scale: 2,
          useCORS: true,
          backgroundColor: '#ffffff',
          scrollY: 0
        },
        jsPDF: {
          unit: 'mm',
          format: 'a4',
          orientation: 'portrait'
        },
        pagebreak: {
          mode: ['avoid-all', 'css', 'legacy']
        }
      };

      await html2pdf()
        .set(options)
        .from(element)
        .save();

      this.notice.set('PDF downloaded successfully.');

    } catch (error) {
      console.error('PDF Generation Error:', error);
      this.error.set('Unable to generate PDF. Please try again.');
    }
  }
}
