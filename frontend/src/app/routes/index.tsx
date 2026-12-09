import type { RouteObject } from 'react-router'

import { Layout } from '../Layout'
import { BillPage } from './BillPage'
import { NewBillPage } from './NewBillPage'
import { NotFoundPage } from './NotFoundPage'

export const routes: RouteObject[] = [
  {
    element: <Layout />,
    children: [
      { path: '/', element: <NewBillPage /> },
      { path: '/b/:shareToken', element: <BillPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
