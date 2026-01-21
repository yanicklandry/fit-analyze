'use client';

import React, { useState, useEffect, use, useMemo } from 'react';
import { 
  Layout, 
  Card, 
  Row, 
  Col, 
  DatePicker,
  Typography,
  Spin,
  message,
  Statistic,
  Progress,
  Tag,
  Space,
  Button,
  Empty,
  Collapse,
  Table,
  Badge,
  Modal,
  Form,
  InputNumber,
  Divider,
  Input,
  Popover,
  Alert,
  List,
  Select
} from 'antd';
import {
  TrophyOutlined,
  HeartOutlined,
  FireOutlined,
  ThunderboltOutlined,
  CalendarOutlined,
  HomeOutlined,
  LeftOutlined,
  RightOutlined,
  SettingOutlined,
  MessageOutlined,
  CopyOutlined,
  SyncOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  InfoCircleOutlined
} from '@ant-design/icons';
import axios from 'axios';
import dayjs from 'dayjs';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

const { Header, Content } = Layout;
const { Title, Text } = Typography;
// const { Panel } = Collapse;
const { TextArea } = Input;

interface WorkoutSet {
  weight: number;
  reps: number;
  distance?: number;
  time?: string;
}

interface DetailedWorkout {
  exercise: string;
  category: string;
  sets: WorkoutSet[];
  total_sets: number;
  total_reps: number;
  max_weight: number;
}

interface DetailedWorkoutsData {
  date: string;
  workouts: DetailedWorkout[];
  total_exercises: number;
  total_sets: number;
}

interface FoodItem {
  name: string;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  quantity: string;
}

interface MealData {
  meal_name: string;
  foods: FoodItem[];
  totals: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
}

interface DetailedMealsData {
  date: string;
  meals: MealData[];
  daily_totals: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
}

interface DailyData {
  date: string;
  weight?: {
    value: number;
    bmi: number;
  };
  activity?: {
    steps: number;
    calories: number;
    distance: number;
    active_minutes: number;
  };
  nutrition?: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
  workouts?: {
    categories: string[];
    total_exercises: number;
    total_reps: number;
    duration_estimate: number; // minutes
  };
  goals: {
    daily_calories: number;
    daily_protein: number;
    daily_carbs: number;
    daily_fat: number;
    height?: number;
  };
}

interface DailyPageProps {
  params: Promise<{
    year: string;
    month: string;
    day: string;
  }>;
}

export default function DailyDashboard({ params }: DailyPageProps) {
  const router = useRouter();
  const [data, setData] = useState<DailyData | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailedWorkouts, setDetailedWorkouts] = useState<DetailedWorkoutsData | null>(null);
  const [detailedMeals, setDetailedMeals] = useState<DetailedMealsData | null>(null);
  const [detailsLoading, setDetailsLoading] = useState<{ workouts: boolean; meals: boolean }>({ workouts: false, meals: false });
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

  // Unwrap params Promise using React.use()
  const { year, month, day } = use(params);
  
  // Parse date from URL parameters (memoize to avoid new instance each render)
  const selectedDate = useMemo(() => dayjs(`${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`), [year, month, day]);

  const fetchDayData = async (date: dayjs.Dayjs) => {
    setLoading(true);
    try {
      const dateStr = date.format('YYYY-MM-DD');
      
      // Fetch data for the specific day
      const response = await axios.get(`http://localhost:8000/data/custom?start_date=${dateStr}&end_date=${dateStr}`);
      const dayData = response.data;
      
      // Process the data for the single day
      const dailyData: DailyData = {
        date: dateStr,
        goals: dayData.goals
      };
      
      // Weight data
      if (dayData.weight_data && dayData.weight_data.length > 0) {
        const weight = dayData.weight_data[0];
        dailyData.weight = {
          value: weight['Weight(kg)'],
          bmi: weight.BMI
        };
      }
      
      // Activity data
      if (dayData.activity_data && dayData.activity_data.length > 0) {
        const activity = dayData.activity_data[0];
        dailyData.activity = {
          steps: activity.TotalSteps || activity.Steps || 0,
          calories: activity.TotalCalories || activity.Calories || 0,
          distance: (activity.TotalDistance || activity.Distance_km || 0) / 1000, // Convert meters to km
          active_minutes: activity.ActiveMinutes || 0
        };
      }
      
      // Nutrition data
      if (dayData.nutrition_data && dayData.nutrition_data.length > 0) {
        const nutrition = dayData.nutrition_data[0];
        if (nutrition.Calories > 0) { // Only show if there's actual data
          dailyData.nutrition = {
            calories: nutrition.Calories,
            protein: nutrition.Protein,
            carbs: nutrition.Carbohydrates,
            fat: nutrition.Fat
          };
        }
      }
      
      // Workout data
      if (dayData.workout_data && dayData.workout_data.length > 0) {
        const workouts = dayData.workout_data;
        const categories = [...new Set(workouts.map((w: any) => w.Category))] as string[];
        const totalExercises = workouts.reduce((sum: number, w: any) => sum + w.ExerciseCount, 0);
        const totalReps = workouts.reduce((sum: number, w: any) => sum + w.TotalReps, 0);
        
        // Estimate workout duration (roughly 2 minutes per exercise on average)
        const durationEstimate = totalExercises * 2;
        
        dailyData.workouts = {
          categories,
          total_exercises: totalExercises,
          total_reps: totalReps,
          duration_estimate: durationEstimate
        };
      }
      
      setData(dailyData);
    } catch (error) {
      console.error('Error fetching daily data:', error);
      message.error('Failed to fetch daily data. Make sure the API server is running.');
    } finally {
      setLoading(false);
    }
  };

  const fetchDetailedWorkouts = async (date: string) => {
    setDetailsLoading(prev => ({ ...prev, workouts: true }));
    try {
      const response = await axios.get(`http://localhost:8000/detailed-workouts/${date}`);
      setDetailedWorkouts(response.data);
    } catch (error) {
      console.error('Error fetching detailed workouts:', error);
      message.error('Failed to fetch detailed workout data');
    } finally {
      setDetailsLoading(prev => ({ ...prev, workouts: false }));
    }
  };

  const fetchDetailedMeals = async (date: string) => {
    setDetailsLoading(prev => ({ ...prev, meals: true }));
    try {
      const response = await axios.get(`http://localhost:8000/detailed-meals/${date}`);
      setDetailedMeals(response.data);
    } catch (error) {
      console.error('Error fetching detailed meals:', error);
      message.error('Failed to fetch detailed meal data');
    } finally {
      setDetailsLoading(prev => ({ ...prev, meals: false }));
    }
  };

  const navigateToDate = (date: dayjs.Dayjs) => {
    const year = date.format('YYYY');
    const month = date.format('MM');
    const day = date.format('DD');
    router.push(`/daily/${year}/${month}/${day}`);
  };

  const handleDateChange = (date: dayjs.Dayjs | null) => {
    if (date) {
      navigateToDate(date);
    }
  };

  const goToPreviousDay = () => {
    const previousDay = selectedDate.subtract(1, 'day');
    navigateToDate(previousDay);
  };

  const goToNextDay = () => {
    const nextDay = selectedDate.add(1, 'day');
    navigateToDate(nextDay);
  };

  const canGoToNextDay = !selectedDate.isSame(dayjs(), 'day');

  const goToToday = () => {
    navigateToDate(dayjs());
  };

  const handleSaveSettings = async (values: { weekly_workouts: number; daily_calories: number; daily_protein: number; daily_carbs: number; daily_fat: number; height?: number }) => {
    try {
      await axios.post('http://localhost:8000/goals', values);
      message.success('Settings updated successfully!');
      setSettingsModalVisible(false);
      // Refresh data to show updated goals
      fetchDayData(selectedDate);
    } catch (error) {
      console.error('Error saving settings:', error);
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
    setSettingsModalVisible(true);
  };

  const generateCoachMessage = () => {
    if (!data) return '';
    
    const dateDisplay = selectedDate.format('MMMM D, YYYY');
    
    const lines = [];
    lines.push(`📅 ${dateDisplay}`);
    
    // Weight line
    if (data.weight) {
      lines.push(`⚖️ Weight: ${data.weight.value}kg`);
    } else {
      lines.push(`⚖️ Weight: Not logged`);
    }
    
    // Steps line  
    if (data.activity) {
      lines.push(`👟 Steps: ${data.activity.steps}`);
    } else {
      lines.push(`👟 Steps: Not logged`);
    }
    
    // Workout line
    if (data.workouts && data.workouts.total_exercises > 0) {
      lines.push(`💪 Workout: ${data.workouts.categories.join(' + ')} (${data.workouts.total_exercises} exercises)`);
    } else {
      lines.push(`💪 Workout: Rest day`);
    }
    
    // Nutrition line
    if (data.nutrition) {
      lines.push(`🍎 Nutrition: ${Math.round(data.nutrition.calories)}cal | P: ${Math.round(data.nutrition.protein)}g | C: ${Math.round(data.nutrition.carbs)}g | F: ${Math.round(data.nutrition.fat)}g`);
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

  useEffect(() => {
    fetchDayData(selectedDate);
    // Clear detailed data when date changes
    setDetailedWorkouts(null);
    setDetailedMeals(null);
    // Only depend on selectedDate, not year/month/day separately
  }, [selectedDate]);

  // Auto-load workout details when workout data becomes available
  useEffect(() => {
    if (data && data.workouts && data.workouts.total_exercises > 0 && !detailedWorkouts && !detailsLoading.workouts) {
      fetchDetailedWorkouts(data.date);
    }
  }, [data, detailedWorkouts, detailsLoading.workouts]);

  if (loading) {
    return (
      <Layout style={{ minHeight: '100vh' }}>
        <Content style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin size="large" />
        </Content>
      </Layout>
    );
  }

  const hasData = data && (data.weight || data.activity || data.nutrition || data.workouts);
  const isToday = selectedDate.isSame(dayjs(), 'day');

  return (
    <Layout style={{ minHeight: '100vh', backgroundColor: '#f5f5f5' }}>
      <Header style={{ backgroundColor: '#fff', padding: '0 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', height: '100%' }}>
          <Title level={3} style={{ margin: 0, color: '#1890ff' }}>
            📅 Daily View
          </Title>
          
          <Space size="middle">
            <Button 
              icon={<LeftOutlined />} 
              onClick={goToPreviousDay}
              type="text"
              size="small"
            />
            
            <DatePicker
              value={selectedDate}
              onChange={handleDateChange}
              format="MMMM D, YYYY"
              allowClear={false}
              suffixIcon={<CalendarOutlined />}
            />
            
            <Button 
              icon={<RightOutlined />} 
              onClick={goToNextDay}
              type="text"
              size="small"
              disabled={!canGoToNextDay}
            />
            
            {!isToday && (
              <Button 
                onClick={goToToday}
                type="primary"
                size="small"
              >
                Today
              </Button>
            )}
            
            <Link href="/">
              <Popover content="Main Dashboard" title={null}>
                <Button 
                  icon={<HomeOutlined />} 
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
        {!hasData ? (
          <Card style={{ textAlign: 'center', marginTop: '50px' }}>
            <Empty
              description={
                <div>
                  <Text>No data available for {selectedDate.format('MMMM D, YYYY')}</Text>
                  <br />
                  <Text type="secondary">Try selecting a different date or update your data sources</Text>
                </div>
              }
            />
          </Card>
        ) : (
          <>
            {/* Date Header */}
            <Card style={{ marginBottom: '24px', textAlign: 'center' }}>
              <Title level={2} style={{ margin: 0, color: '#1890ff' }}>
                {selectedDate.format('dddd, MMMM D, YYYY')}
              </Title>
            </Card>

            {/* Main Data Cards */}
            <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
              {/* Weight Card */}
              {data.weight && (
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="Weight"
                      value={data.weight.value}
                      suffix="kg"
                      prefix={<HeartOutlined />}
                      valueStyle={{ color: '#1890ff' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                      BMI: {data.weight.bmi}
                    </div>
                  </Card>
                </Col>
              )}

              {/* Steps Card */}
              {data.activity && (
                <Col xs={24} sm={12} lg={6}>
                  <Card>
                    <Statistic
                      title="Steps"
                      value={data.activity.steps}
                      prefix={<ThunderboltOutlined />}
                      valueStyle={{ color: '#52c41a' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                      {data.activity.distance.toFixed(1)} km
                    </div>
                  </Card>
                </Col>
              )}

              {/* Workout Summary */}
              <Col xs={24} sm={12} lg={6}>
                <Card style={{ height: '100%' }}>
                  {data.workouts && data.workouts.total_exercises > 0 ? (
                    <>
                      <Statistic
                        title="Workout"
                        value={data.workouts.duration_estimate}
                        suffix="min"
                        prefix={<TrophyOutlined />}
                        valueStyle={{ color: '#722ed1' }}
                      />
                      <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                        {data.workouts.categories.join(' + ')} • {data.workouts.total_exercises} exercises
                      </div>
                    </>
                  ) : (
                    <>
                      <Statistic
                        title="Workout"
                        value="Rest day"
                        prefix={<TrophyOutlined />}
                        valueStyle={{ color: '#999', fontSize: '16px' }}
                        formatter={() => "Rest day"}
                      />
                      <div style={{ marginTop: 8, fontSize: '14px', color: '#999' }}>
                        No strength workouts logged
                      </div>
                    </>
                  )}
                </Card>
              </Col>

              {/* Nutrition Summary */}
              {data.nutrition && (
                <Col xs={24} sm={12} lg={6}>
                  <Card style={{ height: '100%' }}>
                    <Statistic
                      title="Calories"
                      value={Math.round(data.nutrition.calories)}
                      suffix="cal"
                      prefix={<FireOutlined />}
                      valueStyle={{ color: '#ff7300' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '12px', color: '#666' }}>
                      P: {Math.round(data.nutrition.protein)}g | C: {Math.round(data.nutrition.carbs)}g | F: {Math.round(data.nutrition.fat)}g
                    </div>
                  </Card>
                </Col>
              )}
            </Row>

            {/* Nutrition & Meals Section */}
            {data.nutrition && (
              <Card title="Nutrition & Meals" style={{ marginBottom: '24px' }}>
                {/* Nutrition Summary */}
                <Row gutter={[24, 16]} style={{ marginBottom: '20px' }}>
                  <Col xs={24} sm={12} md={8}>
                    <div style={{ textAlign: 'center' }}>
                      <Progress
                        type="circle"
                        percent={Math.round((data.nutrition.calories / data.goals.daily_calories) * 100)}
                        format={percent => `${Math.round(percent || 0)}%`}
                        strokeColor="#ff7300"
                        size={120}
                      />
                      <div style={{ marginTop: 12, fontWeight: 'bold', fontSize: '16px' }}>Calories</div>
                      <div style={{ color: '#666' }}>
                        {Math.round(data.nutrition.calories)} / {data.goals.daily_calories}
                      </div>
                    </div>
                  </Col>
                  <Col xs={24} sm={12} md={16}>
                    <div style={{ paddingLeft: '16px' }}>
                      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid #f0f0f0' }}>
                          <span style={{ fontWeight: 'bold', color: '#8884d8' }}>Protein</span>
                          <span>{Math.round(data.nutrition.protein)}g / {data.goals.daily_protein}g ({Math.round((data.nutrition.protein / data.goals.daily_protein) * 100)}%)</span>
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid #f0f0f0' }}>
                          <span style={{ fontWeight: 'bold', color: '#82ca9d' }}>Carbs</span>
                          <span>{Math.round(data.nutrition.carbs)}g / {data.goals.daily_carbs}g ({Math.round((data.nutrition.carbs / data.goals.daily_carbs) * 100)}%)</span>
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0' }}>
                          <span style={{ fontWeight: 'bold', color: '#ffc658' }}>Fat</span>
                          <span>{Math.round(data.nutrition.fat)}g / {data.goals.daily_fat}g ({Math.round((data.nutrition.fat / data.goals.daily_fat) * 100)}%)</span>
                        </div>
                      </Space>
                    </div>
                  </Col>
                </Row>

                {/* Meal Breakdown */}
                <Collapse
                  items={[
                    {
                      key: '1',
                      label: (
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span>🍽️ Detailed Meal Breakdown</span>
                          {detailedMeals && (
                            <Badge count={detailedMeals.meals.filter(m => m.totals.calories > 0).length} showZero style={{ marginRight: '8px' }}>
                              <span>Meals</span>
                            </Badge>
                          )}
                        </div>
                      ),
                      children: (
                        <div>
                          {detailsLoading.meals ? (
                            <div style={{ textAlign: 'center', padding: '20px' }}>
                              <Spin />
                            </div>
                          ) : detailedMeals ? (
                            <div>
                              {detailedMeals.meals.map((meal, index) => (
                                <Card
                                  key={`${meal.meal_name}-${index}`}
                                  size="small"
                                  title={
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                      <span>{meal.meal_name}</span>
                                      <Tag color="green">{Math.round(meal.totals.calories)} cal</Tag>
                                    </div>
                                  }
                                  style={{ marginBottom: '12px' }}
                                >
                                  {meal.foods.length > 0 ? (
                                    <>
                                      <Row gutter={[8, 4]} style={{ marginBottom: '12px' }}>
                                        <Col xs={6}>
                                          <Text strong>Calories: {Math.round(meal.totals.calories)}</Text>
                                        </Col>
                                        <Col xs={6}>
                                          <Text>Protein: {Math.round(meal.totals.protein)}g</Text>
                                        </Col>
                                        <Col xs={6}>
                                          <Text>Carbs: {Math.round(meal.totals.carbs)}g</Text>
                                        </Col>
                                        <Col xs={6}>
                                          <Text>Fat: {Math.round(meal.totals.fat)}g</Text>
                                        </Col>
                                      </Row>
                                      
                                      <Table
                                        size="small"
                                        dataSource={meal.foods.map((food, foodIndex) => ({
                                          key: foodIndex,
                                          ...food
                                        }))}
                                        columns={[
                                          { title: 'Food', dataIndex: 'name', key: 'name' },
                                          { title: 'Qty', dataIndex: 'quantity', key: 'quantity', width: 80 },
                                          { title: 'Cal', dataIndex: 'calories', key: 'calories', width: 60, render: (value) => Math.round(value) },
                                          { title: 'P', dataIndex: 'protein', key: 'protein', width: 50, render: (value) => Math.round(value) },
                                          { title: 'C', dataIndex: 'carbs', key: 'carbs', width: 50, render: (value) => Math.round(value) },
                                          { title: 'F', dataIndex: 'fat', key: 'fat', width: 50, render: (value) => Math.round(value) }
                                        ]}
                                        pagination={false}
                                        bordered
                                      />
                                    </>
                                  ) : (
                                    <Empty 
                                      image={Empty.PRESENTED_IMAGE_SIMPLE} 
                                      description={`No ${meal.meal_name.toLowerCase()} logged`} 
                                      style={{ margin: '12px 0' }}
                                    />
                                  )}
                                </Card>
                              ))}
                            </div>
                          ) : (
                            <Empty description="Click to load detailed meal data" />
                          )}
                        </div>
                      )
                    }
                  ]}
                  onChange={(key) => {
                    if (key.includes('1') && !detailedMeals && !detailsLoading.meals) {
                      fetchDetailedMeals(data.date);
                    }
                  }}
                />
              </Card>
            )}

            {/* Workout Exercise Details */}
            {data.workouts && data.workouts.total_exercises > 0 && (
              <Card title="Exercise Breakdown" style={{ marginBottom: '24px' }}>
                {/* Quick Exercise Summary */}
                {detailsLoading.workouts ? (
                  <div style={{ textAlign: 'center', padding: '20px' }}>
                    <Spin tip="Loading exercise details..." />
                  </div>
                ) : detailedWorkouts && detailedWorkouts.workouts.length > 0 ? (
                  <div style={{ marginBottom: '16px' }}>
                    <Space direction="vertical" size="small" style={{ width: '100%' }}>
                      {detailedWorkouts.workouts.map((workout, index) => {
                        const reps = workout.sets.map(set => set.reps);
                        const minReps = Math.min(...reps);
                        const maxReps = Math.max(...reps);
                        const repDisplay = minReps === maxReps ? `${workout.total_sets}x${minReps}` : `${workout.total_sets}x${minReps}-${maxReps}`;
                        const weights = workout.sets.map(set => set.weight).filter(w => w > 0);
                        const weightDisplay = weights.length > 0 ? ` @ ${Math.max(...weights)}kg` : '';

                        return (
                          <div key={`summary-${workout.exercise}-${index}`} style={{
                            padding: '8px 12px',
                            backgroundColor: '#fafafa',
                            borderRadius: '4px',
                            fontSize: '14px'
                          }}>
                            <Text><strong>{workout.exercise}</strong>: {repDisplay}{weightDisplay}</Text>
                          </div>
                        );
                      })}
                    </Space>
                  </div>
                ) : detailedWorkouts ? (
                  <div style={{ textAlign: 'center', color: '#999', marginBottom: '16px', fontSize: '14px' }}>
                    No detailed exercise data found for this date
                  </div>
                ) : (
                  <div style={{ textAlign: 'center', color: '#999', marginBottom: '16px', fontSize: '14px' }}>
                    Click below to load exercise details
                  </div>
                )}
                
                <Collapse
                  items={[
                    {
                      key: '1',
                      label: (
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span>📋 Exercise Details</span>
                          {detailedWorkouts && (
                            <Badge count={detailedWorkouts.total_exercises} showZero style={{ marginRight: '8px' }}>
                              <span>Exercises</span>
                            </Badge>
                          )}
                        </div>
                      ),
                      children: (
                        <div>
                          {detailsLoading.workouts ? (
                            <div style={{ textAlign: 'center', padding: '20px' }}>
                              <Spin />
                            </div>
                          ) : detailedWorkouts ? (
                            <div>
                              <Space direction="vertical" style={{ width: '100%' }}>
                                {detailedWorkouts.workouts.map((workout, index) => {
                                  // Show all individual sets in chronological order (last set = newest)
                                  // workout.sets are already in the order they appear in FitNotes (chronological)
                                  const setsList = workout.sets.map(set => {
                                    if (set.weight > 0) {
                                      return `${set.reps}@${set.weight}kg`;
                                    } else {
                                      return `${set.reps}`;
                                    }
                                  }).join(', ');
                                  
                                  return (
                                    <Card key={`detailed-${workout.exercise}-${index}`} size="small">
                                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                                        <div style={{ flex: 1 }}>
                                          <div style={{ display: 'flex', alignItems: 'center', marginBottom: '4px' }}>
                                            <Text strong style={{ fontSize: '16px', marginRight: '8px' }}>
                                              {workout.exercise}
                                            </Text>
                                            <Tag color="purple">{workout.category}</Tag>
                                          </div>
                                          <div style={{ color: '#666', fontSize: '14px', fontFamily: 'monospace' }}>
                                            Sets: {setsList}
                                          </div>
                                        </div>
                                      </div>
                                    </Card>
                                  );
                                })}
                              </Space>
                            </div>
                          ) : (
                            <Empty description="Click to load detailed workout data" />
                          )}
                        </div>
                      )
                    }
                  ]}
                  onChange={(key) => {
                    if (key.includes('1') && !detailedWorkouts && !detailsLoading.workouts) {
                      fetchDetailedWorkouts(data.date);
                    }
                  }}
                />
              </Card>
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
    </Layout>
  );
}