import { Toaster } from 'sonner';
import RequestsList from './components/RequestsList';
import ApproveWithPera from './components/ApproveWithPera';

function App() {
  return (
    <>
      <Toaster position="top-right" />
      <div className="min-h-screen bg-gray-50">
        <header className="bg-white shadow-sm border-b">
          <div className="container mx-auto px-6 py-4">
            <h1 className="text-2xl font-bold text-gray-900">Supply Redistribution System</h1>
            <p className="text-sm text-gray-600">Algorand Blockchain Integration</p>
          </div>
        </header>
        <main className="container mx-auto py-6">
          <div className="mb-6">
            <ApproveWithPera />
          </div>
          <RequestsList />
        </main>
      </div>
    </>
  );
}

export default App;
