#!/usr/bin/env python3
"""Test Zendesk API connection"""

from core.config import settings
import httpx

print(f'Zendesk Subdomain: {settings.zendesk_subdomain}')
print(f'Zendesk Email: {settings.zendesk_email}')
print(f'Has API Token: {bool(settings.zendesk_api_token)}')
print(f'Base URL: {settings.zendesk_base_url}')
print(f'Auth Username: {settings.zendesk_auth[0]}')
print()

# Test 1: Get open tickets
print("Test 1: Fetching open tickets...")
response = httpx.get(
    f'{settings.zendesk_base_url}/tickets.json?status=open',
    auth=settings.zendesk_auth
)
print(f'Status: {response.status_code}')
if response.status_code == 200:
    data = response.json()
    tickets = data.get('tickets', [])
    print(f'Found {len(tickets)} open tickets')
    if tickets:
        for ticket in tickets[:3]:
            print(f"  - Ticket #{ticket['id']}: {ticket['subject']} (Status: {ticket['status']})")
else:
    print(f'Error: {response.text}')

print()

# Test 2: Search tickets
print("Test 2: Searching for tickets...")
search_response = httpx.get(
    f'{settings.zendesk_base_url}/search.json',
    auth=settings.zendesk_auth,
    params={'query': 'type:ticket status:open'}
)
print(f'Status: {search_response.status_code}')
if search_response.status_code == 200:
    search_data = search_response.json()
    results = search_data.get('results', [])
    print(f'Found {len(results)} results')
    if results:
        for result in results[:3]:
            print(f"  - Ticket #{result['id']}: {result['subject']} (Status: {result['status']})")
else:
    print(f'Error: {search_response.text}')

print()

# Test 3: Get specific ticket
print("Test 3: Getting specific ticket 127813...")
ticket_response = httpx.get(
    f'{settings.zendesk_base_url}/tickets/127813.json',
    auth=settings.zendesk_auth
)
print(f'Status: {ticket_response.status_code}')
if ticket_response.status_code == 200:
    ticket = ticket_response.json()['ticket']
    print(f"  - Ticket #{ticket['id']}: {ticket['subject']}")
    print(f"  - Status: {ticket['status']}")
    print(f"  - Description: {ticket['description'][:100]}...")
else:
    print(f'Error: {ticket_response.text}')
