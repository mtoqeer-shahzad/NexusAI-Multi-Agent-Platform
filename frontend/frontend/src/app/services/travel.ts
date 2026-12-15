
import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface TravelRequest {
  message: string;
  thread_id?: string;
}

export interface TravelResponse {
  success: boolean;
  thread_id: string;
  answer: string;
  flight_results: unknown;
  hotel_results: unknown;
  itinerary: unknown;
  llm_calls: number;
}

@Injectable({
  providedIn: 'root'
})
export class Travel {
  private readonly http = inject(HttpClient);

  private readonly apiUrl =
    'https://nexusai-multi-agent-platform-xp4z.onrender.com/api/travel';

  generateTravelPlan(
    request: TravelRequest
  ): Observable<TravelResponse> {
    return this.http.post<TravelResponse>(
      this.apiUrl,
      request
    );
  }
}
