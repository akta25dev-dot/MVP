/**
 * RequestsList Component
 * Displays redistribution requests from blockchain and allows approval via backend.
 */
import { useState, useEffect } from 'react';
import axios from 'axios';
import { toast } from 'sonner';

interface Request {
  req_id: number;
  sku: string;
  store_id: string;
  qty: number;
  status: string;
  nonce?: number;
}

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function RequestsList() {
  const [requests, setRequests] = useState<Request[]>([]);
  const [loading, setLoading] = useState(true);
  const [approving, setApproving] = useState<number | null>(null);

  const fetchRequests = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_BASE}/requests`);
      setRequests(response.data || []);
    } catch (error: any) {
      console.error('Failed to fetch requests:', error);
      toast.error(`Failed to load requests: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRequests();
    // Poll every 5 seconds for new requests
    const interval = setInterval(fetchRequests, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleApprove = async (reqId: number) => {
    try {
      setApproving(reqId);
      const response = await axios.post(`${API_BASE}/approve`, { req_id: reqId });
      toast.success(`Request ${reqId} approved! TX: ${response.data.txid}`);
      // Refresh requests
      await fetchRequests();
    } catch (error: any) {
      console.error('Failed to approve request:', error);
      toast.error(`Failed to approve: ${error.response?.data?.detail || error.message}`);
    } finally {
      setApproving(null);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'approved':
        return 'bg-green-100 text-green-800';
      case 'pending':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="container mx-auto p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Redistribution Requests</h1>
        <button
          onClick={fetchRequests}
          disabled={loading}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50"
        >
          {loading ? 'Loading...' : 'Refresh'}
        </button>
      </div>

      {loading && requests.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-gray-500">Loading requests...</p>
        </div>
      ) : requests.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-gray-500">No requests found</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full bg-white border border-gray-200">
            <thead>
              <tr className="bg-gray-50">
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Request ID
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  SKU
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Store ID
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Quantity
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {requests.map((request) => (
                <tr key={request.req_id} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-mono">
                    {request.req_id}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {request.sku}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-mono">
                    {request.store_id}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {request.qty}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span
                      className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${getStatusColor(
                        request.status
                      )}`}
                    >
                      {request.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {request.status.toLowerCase() === 'pending' && (
                      <button
                        onClick={() => handleApprove(request.req_id)}
                        disabled={approving === request.req_id}
                        className="px-3 py-1 bg-green-500 text-white rounded hover:bg-green-600 disabled:opacity-50"
                      >
                        {approving === request.req_id ? 'Approving...' : 'Approve'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
