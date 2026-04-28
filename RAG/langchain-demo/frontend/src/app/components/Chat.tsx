import { useState, useEffect, useRef } from 'react';
import { data, useNavigate } from 'react-router';
import {
  Menu, Plus, MessageSquare, Settings, User, LogOut, ChevronLeft, Send,
  Search, Bell, FileCode, Upload, Download, Copy, RefreshCw, CheckCircle2,
  Database, FileText, Zap, ChevronRight, Check
} from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Avatar, AvatarFallback, AvatarImage } from './ui/avatar';
import { ScrollArea } from './ui/scroll-area';
import { Textarea } from './ui/textarea';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from './ui/dropdown-menu';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Label } from './ui/label';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "./ui/table";

const API_BASE_URL = "http://localhost:8000";

type StructuredData = {
  testCasesCount: number;
  coverage: number;
  source: string;
  confidence: string;
  testCases: Array<{
    id: string;
    testCase: string;
    priority: 'High' | 'Medium' | 'Low';
    expectedResult: string;
  }>;
  payload: string;
};

type Message = {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  isStructured?: boolean;
  structuredData?: StructuredData;
};

type ChatHistory = {
  id: string;
  title: string;
  messages: Message[];
  createdAt: Date;
};

const SUGGESTED_PROMPTS = [
  "Generate functional cases for Login API",
  "Generate edge cases for Payment API",
  "Modify payload for Create User API",
  "Generate regression pack for Order APIs"
];

const INITIAL_HISTORY: ChatHistory[] = [
  { id: '1', title: 'Login API Functional Cases', messages: [], createdAt: new Date() },
  { id: '2', title: 'Payment API Edge Cases', messages: [], createdAt: new Date() },
  { id: '3', title: 'Create User Payload Update', messages: [], createdAt: new Date() },
];

export function Chat() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [chatHistories, setChatHistories] = useState<ChatHistory[]>(INITIAL_HISTORY);
  const [currentChatId, setCurrentChatId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [profileOpen, setProfileOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [user, setUser] = useState({ name: 'Alex', email: 'alex@enterprise.ai' });
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [copiedPayload, setCopiedPayload] = useState(false);

  const navigate = useNavigate();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  const loadingSteps = [
    "Retrieving API schema...",
    "Reading Swagger docs...",
    "Generating test scenarios...",
    "Finalizing output..."
  ];
  
  useEffect(() => {
    // Scroll to bottom when messages change
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading, loadingStep]);

  useEffect(() => {
    const userData = localStorage.getItem('user');
    if (!userData) {
      // In a real app we'd redirect to login, but for the demo we'll use a mock user if none exists
      if (!userData) {
        localStorage.setItem('user', JSON.stringify({ name: 'Alex QA', email: 'alex@enterprise.ai' }));
      }
    } else {
      setUser(JSON.parse(userData));
    }

    const savedHistories = localStorage.getItem('chatHistories_v2');
    if (savedHistories) {
      setChatHistories(JSON.parse(savedHistories));
    } else {
      localStorage.setItem('chatHistories_v2', JSON.stringify(INITIAL_HISTORY));
    }
  }, [navigate]);

  const createNewChat = () => {
    const newChatId = Date.now().toString();
    setCurrentChatId(newChatId);
    setMessages([]);
  };

  const simulateStructuredResponse = (query: string): StructuredData => {
    return {
      testCasesCount: 27,
      coverage: 93,
      source: 'Swagger + Confluence',
      confidence: 'High',
      testCases: [
        { id: 'TC-001', testCase: 'Valid credentials login', priority: 'High', expectedResult: '200 OK + Auth Token' },
        { id: 'TC-002', testCase: 'Invalid password', priority: 'High', expectedResult: '401 Unauthorized' },
        { id: 'TC-003', testCase: 'Empty payload submission', priority: 'Medium', expectedResult: '400 Bad Request' },
        { id: 'TC-004', testCase: 'SQL Injection in username', priority: 'High', expectedResult: '400 Bad Request / Sanitized' },
        { id: 'TC-005', testCase: 'Concurrent login attempts', priority: 'Low', expectedResult: '429 Too Many Requests' },
      ],
      payload: `{\n  "username": "test_user_01",\n  "password": "SecurePassword123!",\n  "device_id": "req_dev_88912",\n  "session_timeout": 3600\n}`
    };
  };

  const handleSendMessage = async (text: string = inputValue) => {
    if (!text.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: text,
    };

    const newMessages = [...messages, userMessage];

    setMessages(newMessages);
    setInputValue("");
    setIsLoading(true);

    // Build message history for conversation context
    const messageHistory = messages.slice(-5).map(m => ({
      role: m.role,
      content: typeof m.content === 'string' ? m.content : JSON.stringify(m.content)
    }));

    try {
      const res = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: text,
          include_context: true
        }),
      });

      const data = await res.json();

      // Check if response is structured (JSON object from our new backend)
      // Must have is_structured=true AND be a proper object with expected fields
      const isStructuredResponse = data.is_structured === true && 
        typeof data.answer === 'object' && 
        (data.answer.test_cases || data.answer.payload || data.answer.endpoint);
      
      let assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: "",
        isStructured: false,
      };

      // Handle different response types
      if (isStructuredResponse) {
        // Structured JSON response (test cases, payloads)
        const answer = data.answer as any;
        assistantMessage.content = answer.intro || answer.description || "Here are the results:";
        assistantMessage.isStructured = true;
        
        // Transform to frontend's expected format
        assistantMessage.structuredData = {
          testCasesCount: answer.test_cases?.length || 0,
          coverage: data.confidence === 'High' ? 85 : (data.confidence === 'Medium' ? 60 : 30),
          source: data.sources?.join(', ') || 'Swagger',
          confidence: data.confidence || 'High',
          testCases: (answer.test_cases || []).map((tc: any, idx: number) => ({
            id: tc.id || `TC-${String(idx + 1).padStart(3, '0')}`,
            testCase: tc.name || tc.description || "Test case",
            priority: tc.priority as 'High' | 'Medium' | 'Low' || 'Medium',
            expectedResult: tc.expected_result || tc.expectedResult || "200 OK"
          })),
          payload: typeof answer.payload === 'object' ? JSON.stringify(answer.payload, null, 2) : (answer.payload || "")
          
        };
        console.log(JSON.stringify(data.answer));
      } else if (data.intent === 'greeting') {
        // Simple greeting response
        assistantMessage.content = typeof data.answer === 'string' ? data.answer : JSON.stringify(data.answer);
        console.log(JSON.stringify(data.answer));
        assistantMessage.isStructured = false;
      } else if (typeof data.answer === 'string') {
        // Plain text response
        assistantMessage.content = data.answer;
        console.log(JSON.stringify(data.answer));
        assistantMessage.isStructured = false;
      } else if (typeof data.answer === 'object') {
        // Unknown object - stringify it
        assistantMessage.content = JSON.stringify(data.answer, null, 2);
        
        assistantMessage.isStructured = false;
      } 
      else {
        // Fallback
        assistantMessage.content = String(data.answer || "No response found");
        assistantMessage.isStructured = false;
      }
      // else {
      //   assistantMessage.content =
      //     data.answer ||
      //     data.result ||
      //     data.response ||
      //     JSON.stringify(data, null, 2) ||
      //     "No response found!";
      // }

      // Update session_id if provided by backend
      if (data.session_id && !currentChatId) {
        setCurrentChatId(data.session_id);
      }

      setMessages([...newMessages, assistantMessage]);

    } catch (error) {
      setMessages([
        ...newMessages,
        {
          id: (Date.now() + 2).toString(),
          role: "assistant",
          content: "Backend connection failed. Please ensure the server is running.",
          isStructured: false,
        },
      ]);
    }

    setIsLoading(false);
};

  const loadChat = (chatId: string) => {
    const chat = chatHistories.find(h => h.id === chatId);
    if (chat) {
      setCurrentChatId(chatId);
      setMessages(chat.messages || []);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('user');
    navigate('/');
  };

  const handleUpdateProfile = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem('user', JSON.stringify(user));
    setProfileOpen(false);
  };

  const copyPayload = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedPayload(true);
    setTimeout(() => setCopiedPayload(false), 2000);
  };

  const filteredHistory = chatHistories.filter(chat => 
    chat.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex h-screen w-full bg-[#FAFAFA] font-sans text-slate-900 overflow-hidden">
      {/* Left Sidebar */}
      <div 
        className={`${
          sidebarOpen ? 'w-[280px]' : 'w-0'
        } bg-[#0A0A0B] text-zinc-300 flex flex-col transition-all duration-300 ease-in-out overflow-hidden border-r border-zinc-800 shrink-0`}
      >
        <div className="p-5 flex items-center gap-3">
          <div className="bg-blue-600 p-1.5 rounded-lg">
            <Zap className="h-5 w-5 text-white" />
          </div>
          <span className="font-semibold text-zinc-100 tracking-tight text-lg whitespace-nowrap">AI QA Copilot</span>
        </div>

        <div className="px-4 pb-4">
          <Button
            onClick={createNewChat}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-xl shadow-[0_2px_10px_rgba(37,99,235,0.2)] transition-all duration-200 py-5"
          >
            <Plus className="mr-2 h-5 w-5" />
            New Chat
          </Button>
        </div>

        <div className="px-4 pb-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-zinc-500" />
            <Input 
              placeholder="Search chats..." 
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-zinc-900 border-zinc-800 focus-visible:ring-blue-500/50 text-zinc-200 placeholder:text-zinc-500 pl-9 rounded-lg h-9 text-sm"
            />
          </div>
        </div>

        <ScrollArea className="flex-1 px-3">
          <div className="py-2 space-y-0.5">
            <div className="text-xs font-medium text-zinc-500 uppercase tracking-wider px-3 pb-2 pt-4">Recent</div>
            {filteredHistory.map((chat) => (
              <button
                key={chat.id}
                onClick={() => loadChat(chat.id)}
                className={`w-full text-left px-3 py-2.5 rounded-lg transition-all duration-200 flex items-center gap-3 group ${
                  currentChatId === chat.id 
                    ? 'bg-zinc-800 text-zinc-100' 
                    : 'hover:bg-zinc-800/50 hover:text-zinc-100'
                }`}
              >
                <MessageSquare className={`h-4 w-4 shrink-0 ${currentChatId === chat.id ? 'text-blue-500' : 'text-zinc-500 group-hover:text-zinc-400'}`} />
                <span className="truncate text-sm font-medium">{chat.title}</span>
              </button>
            ))}
          </div>
        </ScrollArea>

        <div className="p-4 border-t border-zinc-800 mt-auto">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button className="w-full flex items-center gap-3 p-2 rounded-xl hover:bg-zinc-800/80 transition-colors text-left">
                <Avatar className="h-9 w-9 rounded-lg border border-zinc-700">
                  <AvatarFallback className="bg-zinc-800 text-zinc-200 rounded-lg">{user.name.charAt(0)}</AvatarFallback>
                </Avatar>
                <div className="flex-1 overflow-hidden">
                  <p className="text-sm font-medium text-zinc-100 truncate">{user.name}</p>
                  <p className="text-xs text-zinc-500 truncate">Enterprise Plan</p>
                </div>
                <Settings className="h-4 w-4 text-zinc-500" />
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56 bg-zinc-900 border-zinc-800 text-zinc-200">
              <DropdownMenuItem onClick={() => setProfileOpen(true)} className="focus:bg-zinc-800 focus:text-zinc-100 cursor-pointer">
                <User className="mr-2 h-4 w-4" /> Edit Profile
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => setSettingsOpen(true)} className="focus:bg-zinc-800 focus:text-zinc-100 cursor-pointer">
                <Settings className="mr-2 h-4 w-4" /> Preferences
              </DropdownMenuItem>
              <DropdownMenuSeparator className="bg-zinc-800" />
              <DropdownMenuItem onClick={handleLogout} className="focus:bg-zinc-800 focus:text-red-400 text-red-400 cursor-pointer">
                <LogOut className="mr-2 h-4 w-4" /> Logout
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 bg-white relative shadow-[-10px_0_30px_rgba(0,0,0,0.02)] z-10 rounded-l-2xl border-l border-slate-200/50">
        <header className="h-16 px-6 flex items-center justify-between border-b border-slate-100 bg-white/80 backdrop-blur-md sticky top-0 z-20">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="text-slate-500 hover:bg-slate-100 hover:text-slate-900 -ml-2 rounded-lg"
            >
              {sidebarOpen ? <ChevronLeft className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </Button>
            <div>
              <h1 className="font-semibold text-slate-900 leading-tight">AI QA Copilot</h1>
              <p className="text-xs text-slate-500">Generate API test cases instantly</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="icon" className="text-slate-500 hover:bg-slate-100 rounded-full h-9 w-9">
              <Bell className="h-4.5 w-4.5" />
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button className="flex items-center outline-none">
                  <Avatar className="h-9 w-9 border border-slate-200 shadow-sm cursor-pointer hover:ring-2 hover:ring-blue-100 transition-all">
                    <AvatarFallback className="bg-blue-50 text-blue-700 font-medium">{user.name.charAt(0)}</AvatarFallback>
                  </Avatar>
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <div className="flex items-center justify-start gap-2 p-2">
                  <div className="flex flex-col space-y-1 leading-none">
                    <p className="font-medium">{user.name}</p>
                    <p className="w-[200px] truncate text-sm text-slate-500">{user.email}</p>
                  </div>
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={() => setProfileOpen(true)}>
                  <User className="mr-2 h-4 w-4" /> Edit Profile
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleLogout} className="text-red-600">
                  <LogOut className="mr-2 h-4 w-4" /> Logout
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </header>

        <ScrollArea className="flex-1 px-4 lg:px-8">
          <div className="max-w-4xl mx-auto py-8 lg:py-12 pb-32 flex flex-col gap-8">
            {messages.length === 0 ? (
              <div className="animate-in fade-in slide-in-from-bottom-4 duration-700 ease-out flex flex-col items-center justify-center text-center pt-8">
                {/* Stats Widgets */}
                <div className="flex flex-wrap justify-center gap-4 mb-12">
                  <div className="bg-white border border-slate-200 shadow-sm rounded-2xl px-5 py-4 flex items-center gap-4 w-48">
                    <div className="bg-blue-50 text-blue-600 p-2.5 rounded-xl"><Database className="h-5 w-5" /></div>
                    <div className="text-left">
                      <div className="text-2xl font-bold text-slate-800 tracking-tight">284</div>
                      <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">APIs Indexed</div>
                    </div>
                  </div>
                  <div className="bg-white border border-slate-200 shadow-sm rounded-2xl px-5 py-4 flex items-center gap-4 w-52">
                    <div className="bg-purple-50 text-purple-600 p-2.5 rounded-xl"><CheckCircle2 className="h-5 w-5" /></div>
                    <div className="text-left">
                      <div className="text-2xl font-bold text-slate-800 tracking-tight">12,420</div>
                      <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">Cases Generated</div>
                    </div>
                  </div>
                  <div className="bg-white border border-slate-200 shadow-sm rounded-2xl px-5 py-4 flex items-center gap-4 w-48">
                    <div className="bg-emerald-50 text-emerald-600 p-2.5 rounded-xl"><Zap className="h-5 w-5" /></div>
                    <div className="text-left">
                      <div className="text-2xl font-bold text-slate-800 tracking-tight">327</div>
                      <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">Hours Saved</div>
                    </div>
                  </div>
                </div>

                <div className="bg-blue-600/10 p-4 rounded-full mb-6 text-blue-600">
                  <Zap className="h-8 w-8" />
                </div>
                <h2 className="text-3xl font-bold text-slate-900 mb-3 tracking-tight">What API would you like to test today?</h2>
                <p className="text-slate-500 mb-10 max-w-lg text-lg">Connect your Swagger docs or describe your endpoint to generate comprehensive test suites instantly.</p>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full max-w-3xl">
                  {SUGGESTED_PROMPTS.map((prompt, index) => (
                    <button
                      key={index}
                      onClick={() => handleSendMessage(prompt)}
                      className="text-left px-5 py-4 rounded-xl border border-slate-200 bg-white hover:border-blue-300 hover:shadow-md hover:shadow-blue-500/5 transition-all duration-200 group flex items-center justify-between"
                    >
                      <span className="text-slate-600 font-medium text-sm group-hover:text-slate-900">{prompt}</span>
                      <ChevronRight className="h-4 w-4 text-slate-300 group-hover:text-blue-500 transition-colors" />
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-8 pb-12">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`flex gap-4 ${
                      message.role === 'user' ? 'justify-end' : 'justify-start'
                    } animate-in fade-in slide-in-from-bottom-2 duration-300`}
                  >
                    {message.role === 'assistant' && (
                      <div className="flex-shrink-0 mt-1">
                        <div className="h-8 w-8 rounded-lg bg-blue-600 flex items-center justify-center shadow-sm">
                          <Zap className="h-4 w-4 text-white" />
                        </div>
                      </div>
                    )}
                    
                    <div className={`flex flex-col gap-2 max-w-[85%] ${message.role === 'user' ? 'items-end' : 'items-start'}`}>
                      {/* Message Bubble */}
                      {!message.isStructured && (
                        <div
                          className={`px-5 py-3.5 rounded-2xl text-[15px] leading-relaxed shadow-sm max-w-full overflow-wrap break-word ${
                            message.role === 'user'
                              ? 'bg-blue-600 text-white rounded-tr-sm'
                              : 'bg-white border border-slate-200 text-slate-800 rounded-tl-sm'
                          }`}
                        >
                          {message.content}
                        </div>
                      )}

                      {/* Structured AI Output */}
                      {message.isStructured && message.structuredData && (
                        <div className="w-full space-y-4 max-w-full">
                          <div className="text-[15px] text-slate-700 leading-relaxed pl-1 break-words">{message.content}</div>
                          
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                            <Card className="bg-white border-slate-200 shadow-sm min-w-0">
                              <CardContent className="p-4 flex flex-col gap-1">
                                <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Generated</span>
                                <span className="text-xl font-bold text-slate-900 truncate">{message.structuredData.testCasesCount} Cases</span>
                              </CardContent>
                            </Card>
                            <Card className="bg-white border-slate-200 shadow-sm min-w-0">
                              <CardContent className="p-4 flex flex-col gap-1">
                                <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Coverage</span>
                                <span className="text-xl font-bold text-emerald-600">{message.structuredData.coverage}%</span>
                              </CardContent>
                            </Card>
                            <Card className="bg-white border-slate-200 shadow-sm min-w-0">
                              <CardContent className="p-4 flex flex-col gap-1">
                                <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Source</span>
                                <span className="text-sm font-semibold text-slate-700 truncate mt-1" title={message.structuredData.source}>{message.structuredData.source}</span>
                              </CardContent>
                            </Card>
                            <Card className="bg-white border-slate-200 shadow-sm min-w-0">
                              <CardContent className="p-4 flex flex-col gap-1">
                                <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Confidence</span>
                                <span className="text-sm font-semibold text-slate-700 mt-1 flex items-center gap-1">
                                  <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" /> {message.structuredData.confidence}
                                </span>
                              </CardContent>
                            </Card>
                          </div>

                          <Card className="border-slate-200 shadow-sm overflow-hidden bg-white max-w-full">
                            <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between bg-slate-50/50 shrink-0">
                              <h3 className="font-semibold text-slate-800 flex items-center gap-2">
                                <FileText className="h-4 w-4 text-blue-600 shrink-0" />
                                Test Scenarios
                              </h3>
                              <div className="flex items-center gap-2 shrink-0">
                                <Button variant="outline" size="sm" className="h-8 text-xs font-medium whitespace-nowrap">
                                  <Download className="h-3.5 w-3.5 mr-1.5" /> Export Excel
                                </Button>
                              </div>
                            </div>
                            <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
                              <Table>
                                <TableHeader className="bg-slate-50/80 sticky top-0">
                                  <TableRow className="hover:bg-transparent">
                                    <TableHead className="w-[100px] text-xs font-semibold text-slate-500 uppercase tracking-wider">ID</TableHead>
                                    <TableHead className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Test Case</TableHead>
                                    <TableHead className="w-[120px] text-xs font-semibold text-slate-500 uppercase tracking-wider">Priority</TableHead>
                                    <TableHead className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Expected Result</TableHead>
                                  </TableRow>
                                </TableHeader>
                                <TableBody>
                                  {message.structuredData.testCases.map((tc) => (
                                    <TableRow key={tc.id} className="border-slate-100">
                                      <TableCell className="font-medium text-slate-700 text-xs">{tc.id}</TableCell>
                                      <TableCell className="text-slate-700 text-sm max-w-[200px] truncate">{tc.testCase}</TableCell>
                                      <TableCell>
                                        <Badge variant={tc.priority === 'High' ? 'destructive' : tc.priority === 'Medium' ? 'default' : 'secondary'} className={`text-[10px] font-semibold tracking-wide ${tc.priority === 'High' ? 'bg-rose-100 text-rose-700 hover:bg-rose-100' : tc.priority === 'Medium' ? 'bg-amber-100 text-amber-700 hover:bg-amber-100' : 'bg-slate-100 text-slate-700 hover:bg-slate-100'}`}>
                                          {tc.priority}
                                        </Badge>
                                      </TableCell>
                                      <TableCell className="text-slate-600 text-sm max-w-[200px] truncate">{tc.expectedResult}</TableCell>
                                    </TableRow>
                                  ))}
                                </TableBody>
                              </Table>
                            </div>
                          </Card>

                          <Card className="border-slate-200 shadow-sm overflow-hidden bg-white">
                            <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
                              <h3 className="font-semibold text-slate-800 flex items-center gap-2">
                                <Database className="h-4 w-4 text-purple-600" />
                                Payload Viewer
                              </h3>
                              <div className="flex items-center gap-2">
                                <Button 
                                  variant="ghost" 
                                  size="sm" 
                                  className="h-8 text-xs font-medium text-slate-500 hover:text-slate-900"
                                  onClick={() => message.structuredData && copyPayload(message.structuredData.payload)}
                                >
                                  {copiedPayload ? <Check className="h-3.5 w-3.5 mr-1.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5 mr-1.5" />} 
                                  {copiedPayload ? 'Copied' : 'Copy JSON'}
                                </Button>
                              </div>
                            </div>
                            <div className="bg-[#0D0D0D] p-4 overflow-x-auto text-sm font-mono text-zinc-300 leading-relaxed max-h-[300px] overflow-y-auto">
                              <pre className="whitespace-pre-wrap break-all"><code>{message.structuredData.payload || 'No payload available'}</code></pre>
                            </div>
                          </Card>

                          <div className="flex gap-2 pt-2 flex-wrap">
                            <Button variant="outline" size="sm" className="h-8 text-xs font-medium shadow-sm whitespace-nowrap">
                              <RefreshCw className="h-3.5 w-3.5 mr-1.5" /> Regenerate
                            </Button>
                            <Button variant="outline" size="sm" className="h-8 text-xs font-medium shadow-sm whitespace-nowrap">
                              <FileCode className="h-3.5 w-3.5 mr-1.5" /> Update Swagger
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                
                {isLoading && (
                  <div className="flex gap-4 items-start animate-in fade-in duration-300">
                    <div className="flex-shrink-0 mt-1">
                      <div className="h-8 w-8 rounded-lg bg-blue-600 flex items-center justify-center shadow-sm relative overflow-hidden">
                        <Zap className="h-4 w-4 text-white z-10" />
                        <div className="absolute inset-0 bg-white/20 animate-pulse"></div>
                      </div>
                    </div>
                    <div className="bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-5 py-4 shadow-sm flex flex-col gap-3 min-w-[240px]">
                      <div className="flex items-center gap-3">
                        <div className="h-4 w-4 rounded-full border-2 border-blue-600 border-t-transparent animate-spin" />
                        <span className="text-sm font-medium text-slate-700">{loadingSteps[loadingStep]}</span>
                      </div>
                      <div className="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">
                        <div 
                          className="bg-blue-600 h-full rounded-full transition-all duration-500 ease-out"
                          style={{ width: `${((loadingStep + 1) / loadingSteps.length) * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>
        </ScrollArea>

        {/* Input Area */}
        <div className="p-4 lg:p-6 bg-gradient-to-t from-white via-white to-transparent pt-10 absolute bottom-0 left-0 right-0 w-full">
          <div className="max-w-4xl mx-auto relative group">
            <form 
              onSubmit={(e) => { e.preventDefault(); handleSendMessage(); }}
              className="relative bg-white border border-slate-200 rounded-2xl shadow-[0_4px_20px_rgba(0,0,0,0.04)] focus-within:shadow-[0_4px_25px_rgba(37,99,235,0.1)] focus-within:border-blue-400 transition-all duration-300"
            >
              <Textarea
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Ask for API test cases, payload changes, regression scenarios..."
                className="resize-none border-0 bg-transparent py-4 pl-4 pr-[140px] text-[15px] min-h-[60px] max-h-[200px] focus-visible:ring-0 placeholder:text-slate-400"
                rows={1}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSendMessage();
                  }
                }}
              />
              <div className="absolute right-2 bottom-2.5 flex items-center gap-1.5">
                <Button type="button" variant="ghost" size="icon" className="h-8 w-8 text-slate-400 hover:text-blue-600 hover:bg-blue-50 transition-colors" title="Attach Swagger">
                  <FileCode className="h-4.5 w-4.5" />
                </Button>
                <Button type="button" variant="ghost" size="icon" className="h-8 w-8 text-slate-400 hover:text-blue-600 hover:bg-blue-50 transition-colors" title="Upload Doc">
                  <Upload className="h-4.5 w-4.5" />
                </Button>
                <Button 
                  type="submit" 
                  size="icon" 
                  disabled={!inputValue.trim() || isLoading}
                  className="h-8 w-8 bg-blue-600 hover:bg-blue-700 text-white rounded-lg shadow-sm disabled:opacity-50 disabled:bg-slate-300 transition-all ml-1"
                >
                  <Send className="h-4 w-4 ml-0.5" />
                </Button>
              </div>
            </form>
            <div className="text-center mt-2.5">
              <span className="text-[11px] font-medium text-slate-400">AI QA Copilot can make mistakes. Verify critical test scenarios.</span>
            </div>
          </div>
        </div>
      </div>

      <Dialog open={profileOpen} onOpenChange={setProfileOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Edit Profile</DialogTitle>
            <DialogDescription>Update your personal information and preferences.</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleUpdateProfile} className="space-y-4 py-2">
            <div className="space-y-2">
              <Label htmlFor="profile-name">Full Name</Label>
              <Input
                id="profile-name"
                value={user.name}
                onChange={(e) => setUser({ ...user, name: e.target.value })}
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="profile-email">Work Email</Label>
              <Input
                id="profile-email"
                type="email"
                value={user.email}
                onChange={(e) => setUser({ ...user, email: e.target.value })}
                required
              />
            </div>
            <Button type="submit" className="w-full bg-blue-600 hover:bg-blue-700">
              Save changes
            </Button>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog open={settingsOpen} onOpenChange={setSettingsOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Workspace Settings</DialogTitle>
            <DialogDescription>Manage your workspace preferences and API connections.</DialogDescription>
          </DialogHeader>
          <div className="space-y-6 py-4">
            <div className="space-y-3">
              <h3 className="font-semibold text-sm text-slate-900 uppercase tracking-wider">Integrations</h3>
              <div className="flex items-center justify-between p-3 border border-slate-200 rounded-lg bg-slate-50">
                <div className="flex items-center gap-3">
                  <div className="bg-white p-1.5 rounded shadow-sm border border-slate-100"><FileCode className="h-5 w-5 text-slate-700" /></div>
                  <div>
                    <p className="text-sm font-medium text-slate-900">Swagger URL</p>
                    <p className="text-xs text-slate-500">Connected to api.enterprise.com/docs</p>
                  </div>
                </div>
                <Button variant="outline" size="sm" className="text-xs">Edit</Button>
              </div>
              <div className="flex items-center justify-between p-3 border border-slate-200 rounded-lg bg-slate-50">
                <div className="flex items-center gap-3">
                  <div className="bg-white p-1.5 rounded shadow-sm border border-slate-100"><FileText className="h-5 w-5 text-blue-500" /></div>
                  <div>
                    <p className="text-sm font-medium text-slate-900">Confluence</p>
                    <p className="text-xs text-slate-500">Connected space: QA Docs</p>
                  </div>
                </div>
                <Button variant="outline" size="sm" className="text-xs">Edit</Button>
              </div>
            </div>
            <div className="space-y-3">
              <h3 className="font-semibold text-sm text-slate-900 uppercase tracking-wider">AI Preferences</h3>
              <p className="text-sm text-slate-600 flex justify-between"><span>Default Model</span> <span className="font-medium text-slate-900">GPT-4 Turbo</span></p>
              <p className="text-sm text-slate-600 flex justify-between"><span>Strict Typing Output</span> <span className="font-medium text-slate-900">Enabled</span></p>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}