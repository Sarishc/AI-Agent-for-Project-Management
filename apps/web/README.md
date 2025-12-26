# PM Agent Web

Next.js frontend application for the PM Agent.

## Features

- **Next.js 14** with App Router
- **TypeScript** for type safety
- **Tailwind CSS** for styling
- **Type-safe API Client** with axios
- **Responsive Design** with modern UI

## Project Structure

```
apps/web/
├── src/
│   ├── app/              # Next.js app directory
│   │   ├── layout.tsx    # Root layout
│   │   ├── page.tsx      # Home page
│   │   └── globals.css   # Global styles
│   ├── lib/              # Utilities and clients
│   │   ├── api-client.ts # Type-safe API wrapper
│   │   └── utils.ts      # Helper functions
│   └── types/            # TypeScript type definitions
│       └── api.ts        # API types
├── public/               # Static assets
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── next.config.js
```

## Setup

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

1. Install dependencies:
```bash
npm install
```

2. Copy `env.example` to `.env.local`:
```bash
cp env.example .env.local
```

3. Update the API URL in `.env.local` if needed:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Running

### Development Server

```bash
npm run dev
```

The application will be available at http://localhost:3000

### Production Build

```bash
npm run build
npm run start
```

## Development

### Type Checking

```bash
npm run type-check
```

### Linting

```bash
npm run lint
```

## API Client

The application includes a type-safe API client wrapper in `src/lib/api-client.ts`:

```typescript
import { apiClient } from '@/lib/api-client'

// Example usage
const health = await apiClient.getHealth()
const data = await apiClient.get<MyType>('/api/endpoint')
const result = await apiClient.post<MyType>('/api/endpoint', { data })
```

## Styling

This project uses Tailwind CSS for styling. Utility classes are composed using the `cn()` function from `src/lib/utils.ts`:

```typescript
import { cn } from '@/lib/utils'

<div className={cn('base-class', condition && 'conditional-class')} />
```

## Environment Variables

See `env.example` for all available environment variables.

### Public Variables

- `NEXT_PUBLIC_API_URL` - Backend API URL
- `NEXT_PUBLIC_APP_NAME` - Application name
- `NEXT_PUBLIC_APP_VERSION` - Application version

