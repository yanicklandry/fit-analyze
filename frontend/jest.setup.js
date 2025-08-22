import '@testing-library/jest-dom'

// Mock Next.js router
jest.mock('next/router', () => ({
  useRouter() {
    return {
      route: '/',
      pathname: '/',
      query: {},
      asPath: '/',
      push: jest.fn(),
      replace: jest.fn(),
    }
  },
}))

// Mock Next.js navigation
jest.mock('next/navigation', () => ({
  useRouter() {
    return {
      push: jest.fn(),
      replace: jest.fn(),
      refresh: jest.fn(),
    }
  },
  useSearchParams() {
    return new URLSearchParams()
  },
  usePathname() {
    return '/'
  }
}))

// Mock Ant Design icons
jest.mock('@ant-design/icons', () => ({
  TrophyOutlined: () => <span data-testid="trophy-icon">🏆</span>,
  HeartOutlined: () => <span data-testid="heart-icon">❤️</span>,
  FireOutlined: () => <span data-testid="fire-icon">🔥</span>,
  ThunderboltOutlined: () => <span data-testid="thunderbolt-icon">⚡</span>,
  SettingOutlined: () => <span data-testid="setting-icon">⚙️</span>,
  CalendarOutlined: () => <span data-testid="calendar-icon">📅</span>,
}))

// Mock Recharts
jest.mock('recharts', () => ({
  LineChart: ({ children }) => <div data-testid="line-chart">{children}</div>,
  Line: () => <div data-testid="line" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="cartesian-grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
  Legend: () => <div data-testid="legend" />,
  ResponsiveContainer: ({ children }) => <div data-testid="responsive-container">{children}</div>,
  BarChart: ({ children }) => <div data-testid="bar-chart">{children}</div>,
  Bar: () => <div data-testid="bar" />,
}))

// Mock axios for API calls
jest.mock('axios', () => ({
  get: jest.fn(() => Promise.resolve({ data: {} })),
  post: jest.fn(() => Promise.resolve({ data: {} })),
  put: jest.fn(() => Promise.resolve({ data: {} })),
  delete: jest.fn(() => Promise.resolve({ data: {} })),
}))

// Mock dayjs with extensions
jest.mock('dayjs', () => {
  const originalDayjs = jest.requireActual('dayjs')
  const mockDayjs = jest.fn((date) => {
    if (!date) {
      // Mock "today" as August 21, 2025
      return originalDayjs('2025-08-21')
    }
    return originalDayjs(date)
  })
  
  // Add required methods for dayjs
  mockDayjs.extend = jest.fn()
  mockDayjs.locale = jest.fn()
  mockDayjs.utc = jest.fn()
  
  return {
    __esModule: true,
    default: mockDayjs,
  }
})

// Mock antd components
jest.mock('antd', () => {
  const Layout = ({ children }) => <div data-testid="layout">{children}</div>
  Layout.Header = ({ children }) => <header data-testid="header">{children}</header>
  Layout.Content = ({ children }) => <main data-testid="content" role="main">{children}</main>
  
  const DatePicker = () => <input data-testid="date-picker" />
  DatePicker.RangePicker = () => <input data-testid="range-picker" />
  
  return {
    Layout,
    Card: ({ children, title }) => <div data-testid="card" data-title={title}>{children}</div>,
    Row: ({ children }) => <div data-testid="row">{children}</div>,
    Col: ({ children }) => <div data-testid="col">{children}</div>,
    Statistic: ({ title, value, suffix }) => <div data-testid="statistic">{title}: {value} {suffix}</div>,
    Progress: ({ percent, type }) => <div data-testid="progress" data-percent={percent} data-type={type}></div>,
    Button: ({ children, onClick, disabled }) => <button onClick={onClick} disabled={disabled}>{children}</button>,
    Space: ({ children }) => <div data-testid="space">{children}</div>,
    Typography: {
      Title: ({ children }) => <h1>{children}</h1>,
      Text: ({ children }) => <span>{children}</span>,
    },
    Spin: ({ size }) => <div role="status" data-testid="spin" data-size={size}>Loading...</div>,
    DatePicker,
    Form: {
      useForm: () => [{ validateFields: jest.fn(), setFieldsValue: jest.fn() }],
      Item: ({ children }) => <div>{children}</div>,
    },
    Select: ({ children }) => <select>{children}</select>,
    Modal: ({ children, open, onOk, onCancel }) => open ? <div data-testid="modal">{children}</div> : null,
    InputNumber: () => <input type="number" />,
    message: {
      error: jest.fn(),
      success: jest.fn(),
      info: jest.fn(),
      warning: jest.fn(),
    },
  }
})