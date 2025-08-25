'use client';

import React, { useState, useEffect } from 'react';
import { 
  Layout, 
  Card, 
  Select, 
  Row, 
  Col, 
  Statistic, 
  Progress,
  Typography,
  Spin,
  message,
  DatePicker,
  Space,
  Button,
  Modal,
  Form,
  InputNumber,
  Divider,
  Input,
  Popover,
  Alert,
  List,
  Tag
} from 'antd';
import {
  TrophyOutlined,
  HeartOutlined,
  FireOutlined,
  ThunderboltOutlined,
  SettingOutlined,
  CalendarOutlined,
  MessageOutlined,
  CopyOutlined,
  SyncOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  InfoCircleOutlined
} from '@ant-design/icons';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar
} from 'recharts';
import axios from 'axios';
import dayjs from 'dayjs';
import Link from 'next/link';

const { Header, Content } = Layout;
const { Title } = Typography;
const { RangePicker } = DatePicker;
const { TextArea } = Input;

interface WeightData {
  Date: string;
  'Weight(kg)': number;
  BMI: number;
}

interface WorkoutData {
  Date: string;
  Category: string;
  ExerciseCount: number;
  TotalSets: number;
  TotalReps: number;
  AvgWeight: number;
}

interface ActivityData {
  Date: string;
  TotalSteps: number;
  Steps?: number;
  TotalDistance: number;
  TotalCalories: number;
  ActiveMinutes: number;
}

interface NutritionData {
  Date: string;
  Calories: number;
  Protein: number;
  Carbs: number;
  Carbohydrates: number;
  Fat: number;
}

interface FitnessData {
  period: string;
  weight_data: WeightData[];
  workout_data: WorkoutData[];
  activity_data: ActivityData[];
  nutrition_data: NutritionData[];
  goals: {
    weekly_workouts: number;
    daily_calories: number;
    daily_protein: number;
    daily_carbs: number;
    daily_fat: number;
    height?: number;
  };
  summary: {
    weight?: {
      current: number;
      change: number;
      trend: string;
    };
    workouts?: {
      total_days: number;
      goal_achievement: number;
      categories: string[];
    };
    activity?: {
      avg_steps: number;
      avg_calories: number;
      total_distance: number;
    };
    nutrition?: {
      avg_calories: number;
      avg_protein: number;
      avg_carbs: number;
      avg_fat: number;
      calorie_goal_achievement: number;
      protein_goal_achievement: number;
      carbs_goal_achievement: number;
      fat_goal_achievement: number;
    };
  };
}

export default function Dashboard() {
  const [period, setPeriod] = useState<string>('week');
  const [customDateRange, setCustomDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs] | null>(null);
  const [data, setData] = useState<FitnessData | null>(null);
  const [loading, setLoading] = useState(true);
  const [useCustomRange, setUseCustomRange] = useState(false);
  const [settingsModalVisible, setSettingsModalVisible] = useState(false);
  const [coachModalVisible, setCoachModalVisible] = useState(false);
  const [coachMessage, setCoachMessage] = useState('');
  const [updateLoading, setUpdateLoading] = useState(false);
  const [selectedSource, setSelectedSource] = useState<string>('all');
  const [updateResult, setUpdateResult] = useState<any>(null);
  const [days, setDays] = useState<number>(7);
  const [dataInfo, setDataInfo] = useState<any[]>([]);
  const [showDataInfo, setShowDataInfo] = useState(false);
  const [form] = Form.useForm();

  const fetchData = async (selectedPeriod: string, startDate?: string, endDate?: string) => {
    setLoading(true);
    try {
      let url = `http://localhost:8000/data/${selectedPeriod}`;
      if (startDate && endDate && useCustomRange) {
        url += `?start_date=${startDate}&end_date=${endDate}`;
      }
      const response = await axios.get(url);
      setData(response.data);
    } catch (error) {
      console.error('Error fetching data:', error);
      message.error('Failed to fetch fitness data. Make sure the API server is running.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (useCustomRange && customDateRange) {
      const startDate = customDateRange[0].format('YYYY-MM-DD');
      const endDate = customDateRange[1].format('YYYY-MM-DD');
      fetchData('custom', startDate, endDate);
    } else {
      fetchData(period);
    }
  }, [period, customDateRange, useCustomRange]);

  const handlePeriodChange = (value: string) => {
    setPeriod(value);
    setUseCustomRange(false);
    setCustomDateRange(null);
  };

  const handleDateRangeChange = (dates: any) => {
    if (dates && dates.length === 2) {
      setCustomDateRange([dates[0], dates[1]]);
      setUseCustomRange(true);
    } else {
      setCustomDateRange(null);
      setUseCustomRange(false);
    }
  };

  const handleQuickDateSelect = (days: number) => {
    const endDate = dayjs();
    const startDate = endDate.subtract(days, 'day');
    setCustomDateRange([startDate, endDate]);
    setUseCustomRange(true);
  };

  const handleSaveSettings = async (values: { weekly_workouts: number; daily_calories: number; daily_protein: number; daily_carbs: number; daily_fat: number; height?: number }) => {
    try {
      await axios.post('http://localhost:8000/goals', values);
      message.success('Settings updated successfully!');
      setSettingsModalVisible(false);
      // Refresh data to show updated goals
      if (useCustomRange && customDateRange) {
        const startDate = customDateRange[0].format('YYYY-MM-DD');
        const endDate = customDateRange[1].format('YYYY-MM-DD');
        fetchData('custom', startDate, endDate);
      } else {
        fetchData(period);
      }
    } catch (error: unknown) {
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      console.error('Error saving settings:', errorMessage);
      message.error('Failed to save settings. Please try again.');
    }
  };

  const openSettingsModal = () => {
    if (data?.goals) {
      // Ensure all fields are properly set, including height
      const formValues = {
        ...data.goals,
        height: data.goals.height || undefined  // Convert null to undefined for form
      };
      form.setFieldsValue(formValues);
    }
    setUpdateResult(null); // Clear any previous update results
    setSettingsModalVisible(true);
  };

  const generateCoachMessage = () => {
    if (!data) return '';
    
    const today = dayjs().format('YYYY-MM-DD');
    const todayDisplay = dayjs().format('MMMM D, YYYY');
    
    // Get today's data from the loaded dataset
    const todayWeight = data.weight_data?.find(w => w.Date === today);
    const todayActivity = data.activity_data?.find(a => a.Date === today);
    const todayNutrition = data.nutrition_data?.find(n => n.Date === today);
    const todayWorkouts = data.workout_data?.filter(w => w.Date === today);
    
    const lines = [];
    lines.push(`📅 ${todayDisplay}`);
    
    // Weight line
    if (todayWeight) {
      lines.push(`⚖️ Weight: ${todayWeight['Weight(kg)']}kg`);
    } else {
      lines.push(`⚖️ Weight: Not logged`);
    }
    
    // Steps line  
    if (todayActivity) {
      lines.push(`👟 Steps: ${todayActivity.TotalSteps || todayActivity.Steps || 0}`);
    } else {
      lines.push(`👟 Steps: Not logged`);
    }
    
    // Workout line
    if (todayWorkouts && todayWorkouts.length > 0) {
      const categories = [...new Set(todayWorkouts.map(w => w.Category))];
      const totalExercises = todayWorkouts.reduce((sum, w) => sum + w.ExerciseCount, 0);
      lines.push(`💪 Workout: ${categories.join(' + ')} (${totalExercises} exercises)`);
    } else {
      lines.push(`💪 Workout: Rest day`);
    }
    
    // Nutrition line
    if (todayNutrition && todayNutrition.Calories > 0) {
      lines.push(`🍎 Nutrition: ${Math.round(todayNutrition.Calories)}cal | P: ${Math.round(todayNutrition.Protein)}g | C: ${Math.round(todayNutrition.Carbohydrates)}g | F: ${Math.round(todayNutrition.Fat)}g`);
    } else {
      lines.push(`🍎 Nutrition: Not logged`);
    }
    
    return lines.join('\n');
  };

  const openCoachModal = () => {
    const message = generateCoachMessage();
    setCoachMessage(message);
    setCoachModalVisible(true);
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(coachMessage).then(() => {
      message.success('Message copied to clipboard!');
    }).catch(() => {
      message.error('Failed to copy message');
    });
  };

  const handleUpdateData = async () => {
    setUpdateLoading(true);
    setUpdateResult(null);

    try {
      const response = await axios.post('http://localhost:8000/update-data', {
        source: selectedSource,
        days: days,
        options: selectedSource === 'fitindex' ? { auto: true } : {}
      });

      setUpdateResult({
        success: response.data.success,
        source: selectedSource,
        message: response.data.message,
        details: response.data.details,
        timestamp: new Date().toISOString()
      });

      // Refresh dashboard data after successful update
      if (response.data.success) {
        if (useCustomRange && customDateRange) {
          const startDate = customDateRange[0].format('YYYY-MM-DD');
          const endDate = customDateRange[1].format('YYYY-MM-DD');
          fetchData('custom', startDate, endDate);
        } else {
          fetchData(period);
        }
      }
    } catch (error: unknown) {
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      const errorObj = error as { response?: { data?: { detail?: string; details?: string } }; message?: string };
      setUpdateResult({
        success: false,
        source: selectedSource,
        message: errorObj.response?.data?.detail || errorMessage || 'Update failed',
        details: errorObj.response?.data?.details,
        timestamp: new Date().toISOString()
      });
    } finally {
      setUpdateLoading(false);
    }
  };

  const dataSources = [
    { value: 'all', label: '🔄 All Sources', description: 'Update all data sources simultaneously' },
    { value: 'garmin', label: 'Garmin Connect', description: 'Activity data, steps, calories, heart rate' },
    { value: 'myfitnesspal', label: 'MyFitnessPal', description: 'Nutrition data, calories, macros' },
    { value: 'fitindex', label: 'FitIndex', description: 'Weight and body composition data' },
    { value: 'fitnotes', label: 'FitNotes', description: 'Workout and exercise data' },
  ];

  const getSourceIcon = (source: string) => {
    const icons = {
      all: '🔄',
      garmin: '⌚',
      myfitnesspal: '🍎',
      fitindex: '⚖️',
      fitnotes: '💪'
    };
    return icons[source as keyof typeof icons] || '📊';
  };

  const handleGetDataInfo = async () => {
    setUpdateLoading(true);
    try {
      const response = await axios.get('http://localhost:8000/data-info');
      setDataInfo(response.data.data_sources);
      setShowDataInfo(true);
    } catch (error) {
      console.error('Failed to get data info:', error);
      message.error('Failed to get data status. Make sure the API server is running.');
    } finally {
      setUpdateLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'up to date': return 'green';
      case 'needs update': return 'orange';
      case 'error': return 'red';
      case 'no data': return 'default';
      default: return 'blue';
    }
  };

  const interpolateValue = (prevValue: number, nextValue: number, steps: number, currentStep: number): number => {
    const diff = nextValue - prevValue;
    return prevValue + (diff / (steps + 1)) * currentStep;
  };

  const formatChartData = (rawData: Array<Record<string, any>>, dateField: string, valueField: string) => {
    if (rawData.length === 0) return [];
    
    // Sort data by date
    const sortedData = rawData.sort((a, b) => new Date(a[dateField]).getTime() - new Date(b[dateField]).getTime());
    
    // Create a complete date range
    const startDate = new Date(sortedData[0][dateField]);
    const endDate = new Date(sortedData[sortedData.length - 1][dateField]);
    const dateMap = new Map();
    
    // Map existing data
    sortedData.forEach(item => {
      const dateStr = new Date(item[dateField]).toDateString();
      dateMap.set(dateStr, {
        date: new Date(item[dateField]).toLocaleDateString(),
        value: item[valueField],
        interpolated_value: null,
        isInterpolated: false,
        ...item
      });
    });
    
    const result = [];
    // eslint-disable-next-line prefer-const
    let currentDate = new Date(startDate);
    
    while (currentDate <= endDate) {
      const dateStr = currentDate.toDateString();
      const dateFormatted = currentDate.toLocaleDateString();
      
      if (dateMap.has(dateStr)) {
        result.push(dateMap.get(dateStr));
      } else {
        // Find surrounding data points for interpolation
        let prevPoint = null;
        let nextPoint = null;
        
        // Look for previous point
        for (let i = result.length - 1; i >= 0; i--) {
          if (result[i].value != null && !result[i].isInterpolated) {
            prevPoint = result[i];
            break;
          }
        }
        
        // Look for next point
        for (const [key, value] of dateMap) {
          if (new Date(key) > currentDate && value.value != null) {
            nextPoint = value;
            break;
          }
        }
        
        let interpolatedValue = null;
        if (prevPoint && nextPoint) {
          const prevDate = new Date(prevPoint.date);
          const nextDate = new Date(nextPoint.date);
          const daysBetween = Math.ceil((nextDate.getTime() - prevDate.getTime()) / (1000 * 60 * 60 * 24));
          const daysSincePrev = Math.ceil((currentDate.getTime() - prevDate.getTime()) / (1000 * 60 * 60 * 24));
          
          if (daysBetween > 0) {
            interpolatedValue = interpolateValue(prevPoint.value, nextPoint.value, daysBetween - 1, daysSincePrev - 1);
          }
        }
        
        result.push({
          date: dateFormatted,
          value: null,
          interpolated_value: interpolatedValue,
          isInterpolated: interpolatedValue !== null,
          [dateField]: currentDate.toISOString().split('T')[0],
          [valueField]: null
        });
      }
      
      currentDate.setDate(currentDate.getDate() + 1);
    }
    
    return result;
  };

  if (loading) {
    return (
      <Layout style={{ minHeight: '100vh' }}>
        <Content style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin size="large" />
        </Content>
      </Layout>
    );
  }

  return (
    <Layout style={{ minHeight: '100vh', backgroundColor: '#f5f5f5' }}>
      <Header style={{ backgroundColor: '#fff', padding: '0 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', height: '100%' }}>
          <Title level={3} style={{ margin: 0, color: '#1890ff' }}>
            🏃‍♂️ Fitness Dashboard
          </Title>
          
          <Space size="middle">
            <Select
              value={useCustomRange ? 'custom' : period}
              onChange={handlePeriodChange}
              style={{ width: 150 }}
              options={[
                { label: 'Today', value: 'day' },
                { label: 'Last Week', value: 'week' },
                { label: 'Last Month', value: 'month' },
                { label: 'Last Year', value: 'year' },
                { label: 'All Time', value: 'all' },
                { label: 'Custom Range', value: 'custom', disabled: true }
              ]}
            />
            <RangePicker
              value={customDateRange}
              onChange={handleDateRangeChange}
              style={{ width: 250 }}
              placeholder={['Start Date', 'End Date']}
            />
            <Space size="small">
              <Button size="small" onClick={() => handleQuickDateSelect(7)}>
                Last 7 Days
              </Button>
              <Button size="small" onClick={() => handleQuickDateSelect(30)}>
                Last 30 Days
              </Button>
              <Button size="small" onClick={() => handleQuickDateSelect(90)}>
                Last 90 Days
              </Button>
            </Space>
            
            <Link href="/daily">
              <Popover content="Daily View" title={null}>
                <Button 
                  icon={<CalendarOutlined />} 
                  type="default"
                  size="middle"
                />
              </Popover>
            </Link>
            
            <Popover content="Check in with Coach" title={null}>
              <Button 
                icon={<MessageOutlined />} 
                onClick={openCoachModal}
                type="default"
                size="middle"
              />
            </Popover>
            
            <Popover content="Settings" title={null}>
              <Button 
                icon={<SettingOutlined />} 
                onClick={openSettingsModal}
                type="primary"
                size="middle"
              />
            </Popover>
          </Space>
        </div>
      </Header>

      <Content style={{ padding: '24px', margin: 0 }}>
        {data && (
          <>
            {/* Summary Cards */}
            <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
              {data.summary.weight && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Current Weight"
                      value={data.summary.weight.current}
                      suffix="kg"
                      prefix={<HeartOutlined />}
                      valueStyle={{ color: data.summary.weight.trend === 'decreasing' ? '#3f8600' : '#cf1322' }}
                    />
                    <div style={{ marginTop: 8 }}>
                      Change: {data.summary.weight.change > 0 ? '+' : ''}{data.summary.weight.change.toFixed(1)} kg
                    </div>
                  </Card>
                </Col>
              )}

              {data.summary.workouts && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Workout Goal"
                      value={Math.round(data.summary.workouts.goal_achievement)}
                      suffix="%"
                      prefix={<TrophyOutlined />}
                      valueStyle={{ color: data.summary.workouts.goal_achievement >= 100 ? '#3f8600' : '#faad14' }}
                    />
                    <Progress 
                      percent={Math.min(100, Math.round(data.summary.workouts.goal_achievement))} 
                      size="small" 
                      style={{ marginTop: 8 }}
                    />
                  </Card>
                </Col>
              )}

              {data.summary.activity && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Avg Daily Steps"
                      value={data.summary.activity.avg_steps}
                      prefix={<ThunderboltOutlined />}
                      valueStyle={{ color: '#1890ff' }}
                    />
                    <div style={{ marginTop: 8 }}>
                      Calories: {data.summary.activity.avg_calories}
                    </div>
                  </Card>
                </Col>
              )}

              {data.summary.nutrition && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Calorie Goal"
                      value={Math.round(data.summary.nutrition.calorie_goal_achievement)}
                      suffix="%"
                      prefix={<FireOutlined />}
                      valueStyle={{ color: '#722ed1' }}
                    />
                    <Progress 
                      percent={Math.min(100, Math.round(data.summary.nutrition.calorie_goal_achievement))} 
                      size="small" 
                      style={{ marginTop: 8 }}
                    />
                  </Card>
                </Col>
              )}
            </Row>

            {/* Charts Row */}
            <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
              {/* Weight Chart */}
              {data.weight_data.length > 0 && (
                <Col xs={24} lg={12}>
                  <Card title="Weight Trend">
                    <ResponsiveContainer width="100%" height={300}>
                      <LineChart data={formatChartData(data.weight_data, 'Date', 'Weight(kg)')}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip 
                          formatter={(value, name) => {
                            if (name === 'Weight (estimated)') {
                              return [`${typeof value === 'number' ? value.toFixed(1) : value} kg (estimated)`, 'Weight'];
                            }
                            return [`${value} kg`, name];
                          }}
                        />
                        <Legend />
                        <Line 
                          type="monotone" 
                          dataKey="value" 
                          stroke="#8884d8" 
                          name="Weight (kg)"
                          connectNulls={false}
                          dot={{ fill: "#8884d8", r: 4 }}
                        />
                        <Line 
                          type="monotone" 
                          dataKey="interpolated_value" 
                          stroke="#8884d8" 
                          strokeDasharray="5 5"
                          name="Weight (estimated)"
                          connectNulls={false}
                          dot={{ fill: "#8884d8", r: 3, stroke: "#8884d8", strokeWidth: 2, strokeDasharray: "2 2" }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </Card>
                </Col>
              )}

              {/* Activity Chart */}
              {data.activity_data.length > 0 && (
                <Col xs={24} lg={12}>
                  <Card title="Daily Steps">
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={formatChartData(data.activity_data, 'Date', 'Steps')}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="value" fill="#82ca9d" name="Steps" />
                      </BarChart>
                    </ResponsiveContainer>
                  </Card>
                </Col>
              )}
            </Row>

            {/* Nutrition Charts */}
            {data.nutrition_data.length > 0 && (
              <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
                <Col xs={24} lg={12}>
                  <Card title="Daily Calories">
                    <ResponsiveContainer width="100%" height={300}>
                      <LineChart data={formatChartData(data.nutrition_data, 'Date', 'Calories')}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="value" stroke="#ff7300" name="Calories" />
                        <Line type="monotone" dataKey={() => data.goals.daily_calories} stroke="#ff0000" strokeDasharray="5 5" name="Goal" />
                      </LineChart>
                    </ResponsiveContainer>
                  </Card>
                </Col>

                <Col xs={24} lg={12}>
                  <Card title="Macronutrients">
                    <ResponsiveContainer width="100%" height={300}>
                      <LineChart data={data.nutrition_data.map(item => ({
                        date: new Date(item.Date).toLocaleDateString(),
                        protein: item.Protein,
                        carbs: item.Carbohydrates,
                        fat: item.Fat
                      }))}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="protein" stroke="#8884d8" name="Protein (g)" />
                        <Line type="monotone" dataKey="carbs" stroke="#82ca9d" name="Carbs (g)" />
                        <Line type="monotone" dataKey="fat" stroke="#ffc658" name="Fat (g)" />
                      </LineChart>
                    </ResponsiveContainer>
                  </Card>
                </Col>
              </Row>
            )}

            {/* Nutrition Goals Progress */}
            {data.summary.nutrition && (
              <Row gutter={[16, 16]}>
                <Col span={24}>
                  <Card title="Nutrition Goals Achievement">
                    <Row gutter={[16, 16]}>
                      <Col xs={24} md={6}>
                        <div style={{ textAlign: 'center' }}>
                          <Progress
                            type="circle"
                            percent={Math.round(data.summary.nutrition.calorie_goal_achievement)}
                            format={percent => `${Math.round(percent || 0)}%`}
                            strokeColor="#ff7300"
                          />
                          <div style={{ marginTop: 8, fontWeight: 'bold' }}>Calories</div>
                          <div>{Math.round(data.summary.nutrition.avg_calories)} / {data.goals.daily_calories}</div>
                        </div>
                      </Col>
                      <Col xs={24} md={6}>
                        <div style={{ textAlign: 'center' }}>
                          <Progress
                            type="circle"
                            percent={Math.round(data.summary.nutrition.protein_goal_achievement)}
                            format={percent => `${Math.round(percent || 0)}%`}
                            strokeColor="#8884d8"
                          />
                          <div style={{ marginTop: 8, fontWeight: 'bold' }}>Protein</div>
                          <div>{Math.round(data.summary.nutrition.avg_protein)}g / {data.goals.daily_protein}g</div>
                        </div>
                      </Col>
                      <Col xs={24} md={6}>
                        <div style={{ textAlign: 'center' }}>
                          <Progress
                            type="circle"
                            percent={Math.round(data.summary.nutrition.carbs_goal_achievement)}
                            format={percent => `${Math.round(percent || 0)}%`}
                            strokeColor="#82ca9d"
                          />
                          <div style={{ marginTop: 8, fontWeight: 'bold' }}>Carbs</div>
                          <div>{Math.round(data.summary.nutrition.avg_carbs)}g / {data.goals.daily_carbs}g</div>
                        </div>
                      </Col>
                      <Col xs={24} md={6}>
                        <div style={{ textAlign: 'center' }}>
                          <Progress
                            type="circle"
                            percent={Math.round(data.summary.nutrition.fat_goal_achievement)}
                            format={percent => `${Math.round(percent || 0)}%`}
                            strokeColor="#ffc658"
                          />
                          <div style={{ marginTop: 8, fontWeight: 'bold' }}>Fat</div>
                          <div>{Math.round(data.summary.nutrition.avg_fat)}g / {data.goals.daily_fat}g</div>
                        </div>
                      </Col>
                    </Row>
                  </Card>
                </Col>
              </Row>
            )}
          </>
        )}
      </Content>

      {/* Settings Modal */}
      <Modal
        title="Settings"
        open={settingsModalVisible}
        onCancel={() => setSettingsModalVisible(false)}
        footer={null}
        width={700}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSaveSettings}
          initialValues={data?.goals}
        >
          {/* Personal Information Section */}
          <Typography.Title level={4}>Personal Information</Typography.Title>
          <Row gutter={[16, 16]}>
            <Col span={12}>
              <Form.Item
                label="Height"
                name="height"
                rules={[{ required: false }]}
              >
                <InputNumber
                  min={120}
                  max={250}
                  style={{ width: '100%' }}
                  addonAfter="cm"
                  placeholder="Enter your height"
                />
              </Form.Item>
            </Col>
          </Row>

          <Divider />

          {/* Fitness Goals Section */}
          <Typography.Title level={4}>Fitness Goals</Typography.Title>
          <Row gutter={[16, 16]}>
            <Col span={12}>
              <Form.Item
                label="Weekly Workouts"
                name="weekly_workouts"
                rules={[{ required: true, message: 'Please enter weekly workout goal!' }]}
              >
                <InputNumber
                  min={1}
                  max={14}
                  style={{ width: '100%' }}
                  addonAfter="sessions/week"
                />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="Daily Calories"
                name="daily_calories"
                rules={[{ required: true, message: 'Please enter daily calorie goal!' }]}
              >
                <InputNumber
                  min={1000}
                  max={5000}
                  style={{ width: '100%' }}
                  addonAfter="cal/day"
                />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={[16, 16]}>
            <Col span={8}>
              <Form.Item
                label="Daily Protein"
                name="daily_protein"
                rules={[{ required: true, message: 'Please enter protein goal!' }]}
              >
                <InputNumber
                  min={50}
                  max={500}
                  style={{ width: '100%' }}
                  addonAfter="g/day"
                />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item
                label="Daily Carbs"
                name="daily_carbs"
                rules={[{ required: true, message: 'Please enter carbs goal!' }]}
              >
                <InputNumber
                  min={50}
                  max={800}
                  style={{ width: '100%' }}
                  addonAfter="g/day"
                />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item
                label="Daily Fat"
                name="daily_fat"
                rules={[{ required: true, message: 'Please enter fat goal!' }]}
              >
                <InputNumber
                  min={20}
                  max={200}
                  style={{ width: '100%' }}
                  addonAfter="g/day"
                />
              </Form.Item>
            </Col>
          </Row>

          <Divider />

          {/* Data Update Section */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <Typography.Title level={4} style={{ margin: 0 }}>Data Update</Typography.Title>
            <Button 
              icon={<InfoCircleOutlined />} 
              onClick={handleGetDataInfo}
              loading={updateLoading && showDataInfo}
              size="small"
            >
              Check Data Status
            </Button>
          </div>

          {selectedSource === 'all' && (
            <Alert
              message="Update All Sources"
              description="This will update all data sources (Garmin, MyFitnessPal, FitIndex, and FitNotes) sequentially. This may take several minutes to complete."
              type="info"
              icon={<InfoCircleOutlined />}
              style={{ marginBottom: '16px' }}
              showIcon
            />
          )}

          <Row gutter={[16, 16]}>
            <Col span={12}>
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', marginBottom: '8px', fontWeight: 'bold' }}>Data Source:</label>
                <Select
                  value={selectedSource}
                  onChange={setSelectedSource}
                  style={{ width: '100%' }}
                  placeholder="Select data source"
                >
                  {dataSources.map(source => (
                    <Select.Option key={source.value} value={source.value}>
                      <Space>
                        <span>{getSourceIcon(source.value)}</span>
                        <span>{source.label}</span>
                      </Space>
                    </Select.Option>
                  ))}
                </Select>
                <Typography.Text type="secondary" style={{ fontSize: '12px', display: 'block', marginTop: 4 }}>
                  {dataSources.find(s => s.value === selectedSource)?.description}
                </Typography.Text>
              </div>
            </Col>
            <Col span={12}>
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', marginBottom: '8px', fontWeight: 'bold' }}>Number of Days:</label>
                <Select
                  value={days}
                  onChange={setDays}
                  style={{ width: '100%' }}
                >
                  <Select.Option value={3}>3 days</Select.Option>
                  <Select.Option value={7}>7 days</Select.Option>
                  <Select.Option value={14}>14 days</Select.Option>
                  <Select.Option value={30}>30 days</Select.Option>
                  <Select.Option value={90}>90 days</Select.Option>
                </Select>
              </div>
            </Col>
          </Row>

          <Row gutter={[16, 16]}>
            <Col span={24}>
              <Button
                type="default"
                icon={<SyncOutlined />}
                onClick={handleUpdateData}
                loading={updateLoading}
                style={{ width: '100%', marginBottom: '16px' }}
              >
                {updateLoading 
                  ? (selectedSource === 'all' ? 'Updating All Sources...' : 'Updating Data...') 
                  : (selectedSource === 'all' ? 'Update All Sources' : 'Update Data')
                }
              </Button>
            </Col>
          </Row>

          {/* Update Result */}
          {updateResult && (
            <Row gutter={[16, 16]}>
              <Col span={24}>
                <Alert
                  message={`${updateResult.source.toUpperCase()} Update ${updateResult.success ? 'Successful' : 'Failed'}`}
                  description={
                    <Space direction="vertical" size="small">
                      <Typography.Text>{updateResult.message}</Typography.Text>
                      {updateResult.details && (
                        <Typography.Text type="secondary" style={{ fontSize: '12px', fontFamily: 'monospace' }}>
                          {updateResult.details}
                        </Typography.Text>
                      )}
                      <Typography.Text type="secondary" style={{ fontSize: '12px' }}>
                        {new Date(updateResult.timestamp).toLocaleString()}
                      </Typography.Text>
                    </Space>
                  }
                  type={updateResult.success ? 'success' : 'error'}
                  icon={updateResult.success ? <CheckCircleOutlined /> : <ExclamationCircleOutlined />}
                  showIcon
                  style={{ marginBottom: '16px' }}
                />
              </Col>
            </Row>
          )}

          <div style={{ textAlign: 'right', marginTop: '20px' }}>
            <Space>
              <Button onClick={() => setSettingsModalVisible(false)}>
                Cancel
              </Button>
              <Button type="primary" htmlType="submit">
                Save Settings
              </Button>
            </Space>
          </div>
        </Form>
      </Modal>

      {/* Coach Check-in Modal */}
      <Modal
        title="Check in with Coach"
        open={coachModalVisible}
        onCancel={() => setCoachModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setCoachModalVisible(false)}>
            Close
          </Button>,
          <Button key="copy" type="primary" icon={<CopyOutlined />} onClick={copyToClipboard}>
            Copy Message
          </Button>
        ]}
        width={600}
      >
        <div style={{ marginBottom: '16px' }}>
          <Typography.Text type="secondary">
            Daily summary message for your coach:
          </Typography.Text>
        </div>
        <TextArea
          value={coachMessage}
          onChange={(e) => setCoachMessage(e.target.value)}
          rows={6}
          style={{ fontFamily: 'monospace', fontSize: '14px' }}
          placeholder="Generating daily summary..."
        />
      </Modal>

      {/* Data Status Modal */}
      <Modal
        title="Data Status"
        open={showDataInfo}
        onCancel={() => setShowDataInfo(false)}
        footer={[
          <Button key="close" onClick={() => setShowDataInfo(false)}>
            Close
          </Button>
        ]}
        width={700}
      >
        <List
          dataSource={dataInfo}
          renderItem={(item) => (
            <List.Item>
              <List.Item.Meta
                avatar={<span style={{ fontSize: '24px' }}>{getSourceIcon(item.source)}</span>}
                title={
                  <Space>
                    <Typography.Text strong>{dataSources.find(s => s.value === item.source)?.label || item.source}</Typography.Text>
                    <Tag color={getStatusColor(item.status)}>{item.status}</Tag>
                  </Space>
                }
                description={
                  <Space direction="vertical" size="small">
                    <Typography.Text>Records: {item.record_count.toLocaleString()}</Typography.Text>
                    <Typography.Text type="secondary">Last Update: {item.last_update}</Typography.Text>
                    {item.details && (
                      <Typography.Text type="secondary" style={{ fontSize: '12px' }}>
                        {item.details}
                      </Typography.Text>
                    )}
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      </Modal>
    </Layout>
  );
}
